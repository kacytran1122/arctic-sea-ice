"""Predeclared daily-close risk overlay. See docs/gaspulse-risk.md."""

import json
from statistics import stdev

import numpy as np

from . import paper, study


def sizing(history):
    if len(history) < 21:
        raise ValueError("Missing volatility history")
    tail = history[-21:]
    distance = max(0.5, 2 * stdev([b - a for a, b in zip(tail[:-1], tail[1:], strict=True)]))
    return distance, min(1.0, 1 / distance)


def trigger(side, entry, mark, distance):
    return side * (mark - entry) <= -distance


def simulate(p, days, signs, params, stop, scale):
    # Position changes at close t affect exposure on the following day.
    changes = np.zeros((len(p), 4))
    costs = np.zeros_like(changes)
    exits = np.zeros(4, dtype=int)
    realized = np.zeros(4)
    for i, (sides, (dist, size)) in enumerate(zip(signs, params, strict=True)):
        qty = size if scale else 1.0
        for j, side in enumerate(sides):
            entry = i + 1
            end = i + 7
            if stop:
                for t in range(entry + 1, end - 1):
                    if trigger(side, p[entry], p[t], dist):
                        end = t + 1
                        exits[j] += 1
                        break
            changes[entry, j] += side * qty
            changes[end, j] -= side * qty
            costs[[entry, end], j] += qty * paper.COST / 2
            realized[j] += qty * (side * (p[end] - p[entry]) - paper.COST)
    positions = changes.cumsum(axis=0)
    marks = -costs
    marks[1:] += positions[:-1] * np.diff(p)[:, None]
    equity = marks.cumsum(axis=0)
    np.testing.assert_allclose(positions[-1], 0, atol=1e-9)
    np.testing.assert_allclose(equity[-1], realized, atol=1e-7)
    drops = np.maximum.accumulate(equity, axis=0) - equity
    troughs = drops.argmax(axis=0)
    peaks = [equity[: t + 1, j].argmax() for j, t in enumerate(troughs)]
    monthly = np.add.reduceat(
        marks, [i for i, d in enumerate(days) if not i or d[:7] != days[i - 1][:7]], axis=0
    )
    return (
        dict(
            net=realized.round(3).tolist(),
            drawdown=drops.max(axis=0).round(3).tolist(),
            early=exits.tolist(),
            peak=[days[i] for i in peaks],
            trough=[days[i] for i in troughs],
            curve=monthly.cumsum(axis=0).round(3).tolist(),
        ),
        monthly,
        positions,
    )


def sample():
    root = study.ROOT / "data/gaspulse"
    rows = json.loads((root / "adaptive.json").read_text())
    picks = json.loads((root / "selector.json").read_text())
    market = study.daily["fetch"](study.END + study.DAY)
    days = [str(d) for d in market if d.year >= 2020]
    prices = list(market.values())
    offset = len(prices) - len(days)
    p = prices[offset:]
    if days[:-7] != sorted(rows) or sorted(rows) != sorted(picks):
        raise ValueError("Date mismatch")
    params = []
    signs = []
    for i, d in enumerate(days[:-7]):
        r = rows[d]
        if r["end"] != days[i + 7] or r["actual"] != (p[i + 7] > p[i]):
            raise ValueError("Target changed")
        signs.append(
            [1 if v else -1 for v in (r["base"], r["fixed"], r["signal"], picks[d]["signal"])]
        )
        params.append(sizing(prices[offset + i - 20 : offset + i + 1]))

    return p, days, signs, params


def backtest():
    p, days, signs, params = sample()
    baseline = json.loads(paper.CARD.read_text())

    def run(stop, scale):
        return simulate(p, days, signs, params, stop, scale)

    base, monthly, pos = run(False, False)
    for k in ["net", "drawdown", "curve"]:
        np.testing.assert_allclose(base[k], baseline[k], atol=0.001, rtol=0)
    for j in range(4):
        start = days.index(base["peak"][j])
        end = days.index(base["trough"][j])
        print(
            j,
            base["peak"][j],
            base["trough"][j],
            base["drawdown"][j],
            "different exposures vs original",
            np.count_nonzero(pos[start:end, j] != pos[start:end, 0]),
        )
    both, adjusted, _ = run(True, True)
    diff = adjusted - monthly
    assert len(diff) == 84
    idx = np.random.default_rng(29).integers(84, size=(10000, 84))
    ci = np.percentile(diff[idx].sum(axis=1), [2.5, 97.5], axis=0)
    size = float(np.mean([v[1] for v in params]))
    card = dict(
        base=base,
        both=both,
        stops=run(True, False)[0],
        sizing=run(False, True)[0],
        mean=size,
        ci=ci.round(3).tolist(),
    )
    for k in ("stops", "sizing", "base"):
        del card[k]["curve"]
    study.write(study.ROOT / "web/data/risk.json", card)


if __name__ == "__main__":
    backtest()


def advance(order, following, quote):
    """Consume dated closes in sequence, preserving each completed exit."""
    risk = order["risk"]
    positions = risk["positions"]
    if all("net" in pos for pos in positions):
        return
    stamps = list(map(str, following))
    if stamps[: len(risk["seen"])] != risk["seen"]:
        raise ValueError("Changed session calendar")
    for d in following[len(risk["seen"]) :]:
        price = quote(order["symbol"], d)
        if price is None:
            return
        risk["seen"].append(str(d))
        if len(risk["seen"]) == 1:
            risk["entry"] = price
        for pos, side in zip(positions, order["sides"], strict=True):
            if "net" in pos:
                continue
            value = round(risk["size"] * (side * (price - risk["entry"]) - paper.COST), 6)
            if "trigger" in pos or len(risk["seen"]) == 7:
                pos.pop("open", None)
                pos.update(net=value, exit=str(d), price=price)
            else:
                pos["open"] = value
                if trigger(side, risk["entry"], price, risk["distance"]):
                    pos["trigger"] = str(d)


def lock(order, history, now):
    if "risk" not in order and len(history) >= 21:
        distance, size = sizing(history)
        order["risk"] = dict(
            locked=now.isoformat(),
            distance=distance,
            size=size,
            seen=[],
            positions=[{} for _ in order["sides"]],
        )

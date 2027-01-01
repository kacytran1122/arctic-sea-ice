"""Execution proxy and independent dated-contract paper book. See docs/gaspulse-paper.md."""

import json
import math
import subprocess
from datetime import date, datetime

import numpy as np

from . import matched, study

COST = 0.12
BOOKS = ("matched", "reverse", "adaptive", "selector")
CARD = study.ROOT / "web/data/paper.json"


def replay(days, prices, rows, picks):
    origins = sorted(rows)
    if origins != days[:-7] or origins != sorted(picks):
        raise ValueError("Forecast calendar mismatch")
    sides = []
    for i, d in enumerate(origins):
        r = rows[d]
        if r["end"] != days[i + 7] or r["actual"] != (prices[i + 7] > prices[i]):
            raise ValueError("Revised outcome")
        sides.append([r["base"], r["fixed"], r["signal"], picks[d]["signal"]])
    p = np.asarray(prices)
    signs = 2 * np.asarray(sides, dtype=int) - 1
    gross = signs * (p[7:] - p[1:-6])[:, None]
    net = gross - COST
    # Mark each active tranche, charging half the round trip on each fill.
    marks = np.zeros((len(days), 4))
    for i, side in enumerate(signs):
        marks[i + 1] -= COST / 2
        marks[i + 2 : i + 8] += np.diff(p[i + 1 : i + 8])[:, None] * side
        marks[i + 7] -= COST / 2
    equity = marks.cumsum(axis=0)
    np.testing.assert_allclose(equity[-1], net.sum(axis=0))
    ends = np.array([d[:7] for d in days[7:]])
    months = np.unique(ends)
    totals = np.array([net[ends == m].sum(axis=0) for m in months])
    sizes = np.array([(ends == m).sum() for m in months])
    idx = np.random.default_rng(29).integers(len(months), size=(10000, len(months)))
    means = totals[idx].sum(axis=1) / sizes[idx].sum(axis=1)[:, None]
    early = np.array([int(d[-2:]) <= 10 for d in origins])

    def vector(v):
        return v.round(3).tolist()

    return dict(
        n=len(net),
        start=days[0],
        end=days[-1],
        cost=COST,
        gross=vector(gross.sum(axis=0)),
        net=vector(net.sum(axis=0)),
        stress=vector((gross - 2 * COST).sum(axis=0)),
        drawdown=vector((np.maximum.accumulate(equity, axis=0) - equity).max(axis=0)),
        wins=(net > 1e-9).sum(axis=0).tolist(),
        ci=vector(np.percentile(means, [2.5, 97.5], axis=0)),
        earlyN=int(early.sum()),
        early=vector(net[early].sum(axis=0)),
        years={
            y: vector(net[[d.startswith(y) for d in ends]].sum(axis=0))
            for y in sorted({m[:4] for m in months})
        },
        curve=[vector(equity[np.flatnonzero(ends == m)[-1] + 7]) for m in months],
    )


def backtest():
    root = study.ROOT / "data/gaspulse"
    rows = json.loads((root / "adaptive.json").read_text())
    picks = json.loads((root / "selector.json").read_text())
    prices = {
        str(d): v for d, v in study.daily["fetch"](study.END + study.DAY).items() if d.year >= 2020
    }
    study.write(CARD, replay(list(prices), list(prices.values()), rows, picks))


def update(report, market, now):
    from . import risk

    days = sorted(market)
    last = days[-1]
    key = str(last)
    paper = report.setdefault("paper", dict(orders={}, quotes={}, cost=COST))
    orders = paper["orders"]
    quotes = paper["quotes"]
    paper.update(reference=round(market[last], 3), asOf=key, missing=[])
    if (
        key not in orders
        and last >= study.END
        and now.date() == last + study.DAY
        and 6 <= now.hour < 12
        and all(key in report.get(k, {}) for k in BOOKS)
    ):
        calls = [report[k][key] for k in BOOKS]
        if (
            not calls[0].get("suspended")
            and not calls[0]["progress"]
            and calls[0]["anchor"] == study.daily["fingerprint"](market[last])
            and all(
                type(c["signal"]) is bool and datetime.fromisoformat(c["issued"]) <= now
                for c in calls
            )
        ):
            orders[key] = dict(
                queued=now.isoformat(),
                symbol=matched.symbol(last, 2),
                sides=[1 if c["signal"] else -1 for c in calls],
            )

    if (
        key in orders
        and now.date() == last + study.DAY
        and 6 <= now.hour < 12
        and "entryDay" not in orders[key]
    ):
        risk.lock(orders[key], [market[d] for d in days[-21:]], now)

        if "risk" in orders[key]:
            orders[key].setdefault(
                "sizing", dict(locked=now.isoformat(), size=orders[key]["risk"]["size"])
            )

    def quote(symbol, d):
        tag = f"{symbol}/{d}"
        if tag not in quotes and tag not in paper["missing"]:
            try:
                value = matched.lookup(symbol, d)
                if not math.isfinite(value) or value <= 0:
                    raise ValueError("Invalid TTF price")
                quotes[tag] = round(value, 3)
            except (
                OSError,
                ValueError,
                KeyError,
                IndexError,
                TypeError,
                subprocess.SubprocessError,
            ):
                paper["missing"].append(tag)
        return quotes.get(tag)

    for origin, o in orders.items():
        pending_risk = "risk" in o and any("net" not in pos for pos in o["risk"]["positions"])
        if "net" in o and not pending_risk:
            continue
        if "net" not in o:
            o.pop("open", None)
            o.pop("mark", None)
            o.get("sizing", {}).pop("open", None)
        d = date.fromisoformat(origin)
        if d not in market:
            paper["missing"].append(origin)
            continue
        i = days.index(d)
        following = days[i + 1 : i + 8]
        if not following:
            continue
        if o.setdefault("entryDay", str(following[0])) != str(following[0]):
            paper["missing"].append(origin)
            continue
        if pending_risk:
            risk.advance(o, following, quote)
        if "net" in o:
            continue
        symbol = o["symbol"]
        entry = quote(symbol, following[0])
        final = len(following) == 7
        if final:
            o.setdefault("exitDay", str(following[-1]))
        end = date.fromisoformat(o["exitDay"]) if "exitDay" in o else following[-1]
        mark = quote(symbol, end)
        if entry is None:
            continue
        o["entry"] = entry
        if mark is None:
            continue
        o["mark"] = mark
        o["net" if "exitDay" in o else "open"] = [
            round(s * (mark - entry) - COST, 3) for s in o["sides"]
        ]
        if "sizing" in o:
            field = "net" if "net" in o else "open"
            scaled = o["sizing"]
            scaled[field] = [round(scaled["size"] * v, 8) for v in o[field]]
    report["paperFailed"] = bool(paper["missing"])


if __name__ == "__main__":
    backtest()

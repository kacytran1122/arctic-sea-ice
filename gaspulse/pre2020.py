"""Pre-2020 transfer check. See docs/gaspulse-pre2020.md."""

import csv
import hashlib
import io
import json
import math
import sys
from datetime import date, datetime
from pathlib import Path

import numpy as np

from . import (
    accuracy,
    adaptive,
    agent,
    early_reverse,
    paper,
    regime,
    reverse,
    risk,
    selector,
    study,
)

CARD = study.ROOT / "web/data/pre2020.json"
CUTOFF = date(2020, 1, 1)


def ice_prices(raw):
    if (
        hashlib.sha256(raw).hexdigest()
        != "0368e530e4a68d10caca43a9d5d04fe15f60d90810cd6e0cab747c3ad93ccc0e"
    ):
        raise ValueError("ICE source changed")
    prices = {}
    for r in csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))):
        day = datetime.strptime(r["Date"], "%m/%d/%Y").date()
        if day >= CUTOFF:
            continue
        v = float(r["Price"])
        if not math.isfinite(v) or v <= 0 or day in prices or day.weekday() > 4:
            raise ValueError("Invalid ICE close")
        prices[day] = v
    if len(prices) != 512:
        raise ValueError("Incomplete ICE history")
    return dict(sorted(prices.items()))


def decisions(market):
    days = sorted(d for d in market if d < CUTOFF)
    values = np.array([market[d] for d in days])
    idx = {str(d): i for i, d in enumerate(days)}
    series = dict(agent.signals(days, values))["return21"]
    history = {}
    for stamp, row in study.pair(days, values, series, 7, test_start=date(2019, 1, 1)):
        i = idx[stamp]
        if i < 273:
            continue
        base = row["signal"]
        state = regime.classify(values[: i + 1])
        estimate = accuracy.decide(stamp, base, state, history)["estimate"]
        decision = adaptive.decide(stamp, base, estimate, state, history)
        decision.update(base=base, estimate=estimate, fixed=reverse.direction(base, estimate))
        choice = selector.decide(stamp, decision, history)
        history[stamp] = dict(
            **decision, switch=choice["signal"], actual=row["actual"], end=row["end"]
        )
    return history


def verify_nymex(market, rows):
    archive = json.loads(early_reverse.AUDIT.read_text())["rows"]
    if (
        len(market) != 551
        or min(market) != study.daily["FIRST"]
        or set(rows) != {d for d, r in archive.items() if r["end"] < "2020"}
    ):
        raise ValueError("NYMEX calendar mismatch")
    for d, r in rows.items():
        if (
            any(r[k] != archive[d][k] for k in ("base", "actual", "estimate", "end", "state"))
            or r["fixed"] != archive[d]["trial"]
        ):
            raise ValueError("NYMEX archive mismatch")


def evaluate(market, nymex=False):
    rows = decisions(market)
    if nymex:
        verify_nymex(market, rows)
    days = sorted(str(d) for d in market if d < CUTOFF)
    prices = [market[date.fromisoformat(d)] for d in days]
    start = days.index(min(rows))
    if days[start:-7] != list(rows):
        raise ValueError("Missing decisions")
    params = [risk.sizing(prices[i - 20 : i + 1]) for i in range(start, len(days) - 7)]
    sides = np.array(
        [[1 if r[k] else -1 for k in ("base", "fixed", "signal", "switch")] for r in rows.values()]
    )
    p = np.asarray(prices[start:])
    stats, _, _ = risk.simulate(p, days[start:], sides, params, False, True)
    qty = np.array([v for _, v in params])
    pnl = qty[:, None] * (sides * (p[7:] - p[1:-6])[:, None] - paper.COST)
    np.testing.assert_allclose(pnl.sum(axis=0), stats["net"], atol=0.00051, rtol=0)
    n = len(rows)
    gaps = pnl[:, 1:2] - pnl
    rng = np.random.default_rng(29)
    samples = []
    for _ in range(200):
        starts = rng.integers(n, size=(100, (n + 20) // 21))
        indices = ((starts[:, :, None] + np.arange(21)) % n).reshape(100, -1)[:, :n]
        samples.append(gaps[indices].sum(axis=1))
    ci = np.quantile(np.concatenate(samples), [0.05 / 6, 1 - 0.05 / 6], axis=0)
    return dict(
        n=n,
        first=min(rows),
        last=max(rows),
        end=days[-1],
        mean=float(qty.mean()),
        net=stats["net"],
        drawdown=stats["drawdown"],
        gap=gaps.sum(axis=0).round(3).tolist(),
        ci=ci.round(3).tolist(),
        different=(sides != sides[:, 1:2]).sum(axis=0).tolist(),
        unique=len(set(map(tuple, sides.T))),
    )


if __name__ == "__main__":
    ice = ice_prices(Path(sys.argv[1]).read_bytes())
    nymex = study.daily["prices"](Path(sys.argv[2]).read_bytes(), CUTOFF)
    study.write(CARD, dict(ice=evaluate(ice), nymex=evaluate(nymex, True)))

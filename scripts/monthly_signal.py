"""Reproduce the fixed monthly direction test in docs/monthly-signal.md."""

import json
from datetime import date, timedelta
from itertools import permutations

import numpy as np

from seaice import paths
from seaice.daily import read_table
from seaice.ice_trend import features, probabilities
from seaice.outlook import LEADS, estimate, observed
from seaice.price_links import holm
from seaice.prices import read_prices

END = 2026
MONTHS = (8, 9, 10)
MARKETS = {
    "sea_freight": (2010, -1),
    "bulk_freight": (2010, -1),
    "gas_europe": (2018, 1),
    "gas_asia": (2018, -1),
    "gas_gap": (2018, -1),
}


def normal(history, issued, target):
    sample = []
    for year in range(issued.year - 20, issued.year):
        pivot = target.replace(year=year)
        for delta in range(-7, 8):
            day = pivot + timedelta(days=delta)
            if day in history:
                sample.append(history[day])
    if len(sample) < 20:
        raise ValueError("Incomplete climatology")
    return (1 + sum(sample)) / (2 + len(sample))


def signals(rows):
    valid = {r.day: r for r in rows if observed(r) and r.final}
    result = []
    for lead in LEADS:
        gap = timedelta(days=lead + 2)
        examples = {t: features(valid, t - gap, t) for t in sorted(valid) if t.year < END}
        for y in range(2010, END):
            issues = [date(y, m, 1) - timedelta(days=1) for m in MONTHS]
            targets = [i + timedelta(days=lead) for i in issues]
            if any(examples[t] is None for t in targets):
                raise ValueError("Incomplete ice history")
            trend = probabilities(valid, examples, y, targets)
            for issued, t in zip(issues, targets, strict=True):
                history = {d: r.open for d, r in valid.items() if d <= issued - timedelta(days=8)}
                base = estimate(history, valid[t - gap], issued, lead)
                result.append(
                    dict(
                        issue=str(issued),
                        target=str(t),
                        lead=lead,
                        normal=normal(history, issued, t),
                        original=base["p"],
                        trend=trend[t],
                    )
                )
        print("Completed ice replay", lead, flush=True)
    return result


def up(table, market, y, m):
    def value(month):
        r = table[f"{y}-{month:02d}"]
        return r["gas_asia"] / r["gas_europe"] if market == "gas_gap" else r[market]

    return value(m) > value(m - 1)


def calendar(table, market, y, m):
    return sum(up(table, market, k, m) for k in range(y - 5, y)) >= 3


def calls(delta, direction, benchmark):
    return np.where(delta == 0, benchmark, delta * direction > 0)


def compare(pred, actual, benchmark, order, exact):
    if pred.shape != actual.shape or benchmark.shape != actual.shape:
        raise ValueError("Mismatched price observations")
    hit = pred == actual
    base = benchmark == actual
    gain = hit.astype(int) - base.astype(int)
    k = int(hit.sum())
    null = (pred == actual[order]).sum(axis=(1, 2))
    p = (int((null >= k).sum()) + int(not exact)) / (len(order) + int(not exact))
    return dict(
        n=int(hit.size),
        hits=k,
        calendar=int(base.sum()),
        p=p,
        halves=[int(part.sum()) for part in np.split(gain, 2)],
    )


def qualifies(r):
    return (
        r["adjusted"] < 0.05
        and 2 * r["hits"] > r["n"]
        and r["hits"] > r["calendar"]
        and min(r["halves"]) > 0
    )


def test_markets(ice, table):
    rng = np.random.default_rng(20261228)
    orders = {
        8: np.array(list(permutations(range(8)))),
        16: rng.random((100000, 16)).argsort(axis=1),
    }
    results = []
    for market, (start, direction) in MARKETS.items():
        years = range(start, END)
        actual = np.array([[up(table, market, y, m) for m in MONTHS] for y in years])
        bench = np.array([[calendar(table, market, y, m) for m in MONTHS] for y in years])
        for h in LEADS:
            sample = [r for r in ice if r["lead"] == h and int(r["target"][:4]) >= start]
            if [r["target"][:7] for r in sample] != [f"{y}-{m:02d}" for y in years for m in MONTHS]:
                raise ValueError("Missing or out-of-order issue")
            for model in ("original", "trend"):
                delta = np.array([r[model] - r["normal"] for r in sample]).reshape(actual.shape)
                stats = compare(
                    calls(delta, direction, bench),
                    actual,
                    bench,
                    orders[len(years)],
                    len(years) == 8,
                )
                results.append(dict(market=market, start=start, model=model, lead=h, **stats))
    for r, p in zip(results, holm([x["p"] for x in results]), strict=True):
        r["adjusted"] = p
        r["passes"] = qualifies(r)
    return results


if __name__ == "__main__":
    ice = signals(read_table(paths.DAILY_TABLE))
    results = test_markets(ice, read_prices(paths.PRICES))
    output = paths.SITE_DATA.parent / "monthly-signal.json"
    output.write_text(json.dumps(dict(results=results, ice=ice), indent=1, allow_nan=False) + "\n")
    for r in results:
        print(
            r["market"],
            r["lead"],
            r["model"],
            r["hits"],
            r["calendar"],
            r["halves"],
            round(r["p"], 5),
            round(r["adjusted"], 5),
            r["passes"],
        )

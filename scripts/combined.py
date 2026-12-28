"""Frozen seasonality plus ice test in docs/combined.md."""

import json
from itertools import permutations

import numpy as np

from seaice import paths
from seaice.price_links import holm
from seaice.prices import read_prices

PUBLIC = paths.SITE_DATA.parent
MARKETS = {
    "sea_freight": (2010, -1),
    "bulk_freight": (2010, -1),
    "gas_europe": (2018, 1),
    "gas_asia": (2018, -1),
    "gas_gap": (2018, -1),
}


def panels():
    prices = read_prices(paths.PRICES)
    for market, (start, sign) in MARKETS.items():

        def value(y, m, key=market):
            row = prices[f"{y}-{m:02}"]
            return row["gas_asia"] / row["gas_europe"] if key == "gas_gap" else row[key]

        values = [
            [value(y, m) > value(y, m - 1) for m in (8, 9, 10)] for y in range(start - 5, 2026)
        ]
        yield market, start, sign, np.array(values), 5
    charters = json.loads((PUBLIC / "charters.json").read_text())["months"]
    yield (
        "charters",
        2020,
        -1,
        np.array([[charters[f"{y}-{m:02}"] for m in (8, 9, 10)] for y in range(2019, 2026)]),
        1,
    )
    ships = json.loads((PUBLIC / "vessels.json").read_text())
    assert ships["targets"] == [f"{y}-{m:02}" for y in range(2020, 2025) for m in (8, 9, 10)]
    for market in ("share", "departures"):
        row = next(r for r in ships["results"] if r["measure"] == market)
        yield market, 2021, 1, (np.array(row["calls"]) == row["correct"]).reshape(-1, 3), 1


def season(values, warm):
    scores = []
    for i in range(warm, len(values)):
        past = values[i - 5 : i] if warm == 5 else values[:i]
        scores.append((2 * past.sum(axis=0) - len(past)) / len(past))
    return np.array(scores)


def blend(c, ice):
    score = c + ice
    return np.where(score == 0, c > 0, score > 0)


def compare(actual, c, ice, orders):
    base = (c > 0) == actual
    right = blend(c, ice) == actual
    gain = right.astype(int) - base.astype(int)
    null = (blend(c, ice[orders]) == actual).sum(axis=(1, 2))
    extra = int(len(actual) == 16)
    return dict(
        n=int(actual.size),
        calendar=int(base.sum()),
        hits=int(right.sum()),
        wins=int((gain > 0).sum()),
        losses=int((gain < 0).sum()),
        halves=[int(x.sum()) for x in np.split(gain, 2)],
        p=(int((null >= right.sum()).sum()) + extra) / (len(orders) + extra),
    )


def replay():
    ice = json.loads((PUBLIC / "monthly-signal.json").read_text())["ice"]
    lookup = {(r["issue"], r["lead"]): r for r in ice}
    orders = {n: np.array(list(permutations(range(n)))) for n in (4, 6, 8)}
    orders[16] = np.random.default_rng(20261228).random((100000, 16)).argsort(axis=1)
    results = []
    for market, start, sign, values, warm in panels():
        actual = values[warm:]
        c = season(values, warm)
        n = len(actual)
        years = range(start, start + n)
        for lead in (1, 3, 7, 14):
            rows = [
                lookup[f"{y}-{day}", lead] for y in years for day in ("07-31", "08-31", "09-30")
            ]
            assert [r["target"][:7] for r in rows] == [
                f"{y}-{m:02}" for y in years for m in (8, 9, 10)
            ]
            signals = {
                model: np.array([sign * (r[model] - r["normal"]) for r in rows]).reshape(n, 3)
                for model in ("original", "trend")
            }
            signals["both"] = (signals["original"] + signals["trend"]) / 2
            for model, signal in signals.items():
                results.append(
                    dict(
                        market=market,
                        lead=lead,
                        model=model,
                        start=start,
                        end=years[-1],
                        **compare(actual, c, signal, orders[n]),
                    )
                )
    for r, p in zip(results, holm([r["p"] for r in results]), strict=True):
        r.update(adjusted=p, passes=p < 0.05 and r["hits"] * 2 > r["n"] and min(r["halves"]) > 0)
    return results


if __name__ == "__main__":
    rows = replay()
    (PUBLIC / "combined.json").write_text(json.dumps(rows, indent=1) + "\n")
    for r in rows[::12]:
        block = [x for x in rows if x["market"] == r["market"]]
        print(
            r["market"],
            r["calendar"],
            r["n"],
            [x["hits"] for x in block],
            min(x["adjusted"] for x in block),
        )

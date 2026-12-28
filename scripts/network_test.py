"""Replay the frozen comparison in docs/network-test.md."""

import csv
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]


def replay():
    ice = json.loads((ROOT / "data/network-ice.json").read_text())
    gas = json.loads((ROOT / "data/network-supply.json").read_text())
    with (ROOT / "data/prices.csv").open() as f:
        prices = {r["month"]: float(r["gas_europe"]) for r in csv.DictReader(f) if r["gas_europe"]}

    def pressure(p):
        return gas["backup"][int(12 * p + 0.5)]

    rows = []
    for obs in ice["rows"]:
        year, month = map(int, obs["month"].split("-"))

        def change(y, m=month):
            return prices[f"{y}-{m:02}"] - prices[f"{y}-{m - 1:02}"]

        vote = sum(1 if change(y) > 0 else -1 for y in range(year - 5, year)) / 5
        p, usual = obs["p"], obs["usual"]
        net = vote + (pressure(p) - pressure(usual)) / 12
        rows.append(
            dict(
                month=obs["month"],
                price=prices[obs["month"]],
                delta=change(year),
                up=change(year) > 0,
                calls=[vote > 0, vote + p - usual > 0, net > 0],
                p=p,
                usual=usual,
            )
        )
    assert [r["month"] for r in rows] == [
        f"{y}-{m:02}" for y in range(2004, 2027) for m in (8, 9, 10)
    ]
    correct = np.array([r["calls"] for r in rows]) == np.array([r["up"] for r in rows])[:, None]
    diffs = correct[:, 2].astype(int) - correct[:, 0]
    by_year = diffs.reshape(-1, 3).mean(axis=1)
    samples = np.random.default_rng(20261228).choice(by_year, (10000, 23)).mean(axis=1)
    return dict(
        **gas,
        rows=rows,
        correct=correct.sum(axis=0).tolist(),
        n=len(rows),
        ci=np.quantile(samples, [0.025, 0.975]).tolist(),
        wins=int(sum(diffs > 0)),
        losses=int(sum(diffs < 0)),
        train=ice["n"],
        brier=[
            float(np.mean([(r[k] - r["open"]) ** 2 for r in ice["rows"]])) for k in ("usual", "p")
        ],
    )


if __name__ == "__main__":
    result = replay()
    print({k: v for k, v in result.items() if k not in ("rows", "backup")})
    (ROOT / "web/public/network.json").write_text(
        json.dumps(result, allow_nan=False, indent=1) + "\n"
    )

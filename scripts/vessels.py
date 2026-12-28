"""Frozen LNG-T3 backtest. See docs/vessels.md."""

import csv
import json
import sys
from itertools import permutations
from pathlib import Path

import numpy as np

from seaice import paths
from seaice.price_links import holm

PUBLIC = paths.SITE_DATA.parent
INPUT = paths.ROOT / "data/yamal-voyages.json"
YEARS = list(range(2020, 2025))
MONTHS = [f"{y}-{m:02}" for y in YEARS for m in (7, 8, 9, 10)]
ASIA = {"China", "Hong Kong", "Taiwan", "Japan", "South Korea"}


def aggregate(rows):
    seen = set()
    monthly = {m: dict(total=0, asia=0) for m in MONTHS}
    for r in rows:
        if r["from_terminal"] != "Yamal LNG Terminal" or r["voyage"] != "export":
            continue
        key = r["IMO"], r["start_date"]
        if key in seen or not r["to_country"]:
            raise ValueError("Duplicate or unknown destination")
        seen.add(key)
        m = r["start_date"][:7]
        if m in monthly:
            monthly[m]["total"] += 1
            monthly[m]["asia"] += int(r["to_country"] in ASIA)
    if any(not r["total"] for r in monthly.values()):
        raise ValueError("Missing month")
    return monthly


def replay(monthly):
    if list(monthly) != MONTHS or not all(
        0 <= v["asia"] <= v["total"] and v["total"] for v in monthly.values()
    ):
        raise ValueError("Invalid monthly panel")
    keys = [m for m in MONTHS if not m.endswith("-07")]
    ice = json.loads((PUBLIC / "monthly-signal.json").read_text())["ice"]
    lookup = {(r["issue"], r["lead"]): r for r in ice}
    orders = np.array(list(permutations(range(5))))
    scores = []
    for measure in ("departures", "share"):
        actual = []
        for m in keys:
            a = monthly[f"{m[:4]}-{int(m[5:]) - 1:02}"]
            b = monthly[m]
            actual.append(
                b["total"] > a["total"]
                if measure == "departures"
                else b["asia"] * a["total"] > a["asia"] * b["total"]
            )
        shuffled = np.array(actual).reshape(5, 3)[orders].reshape(-1, 15)
        for lead in (1, 3, 7, 14):
            rows = [
                lookup[f"{y}-{day}", lead] for y in YEARS for day in ("07-31", "08-31", "09-30")
            ]
            assert [r["target"][:7] for r in rows] == keys
            for model in ("original", "trend"):
                calls = [r[model] >= r["normal"] for r in rows]
                correct = np.array(calls) == actual
                hits = int(correct.sum())
                p = float(((shuffled == calls).sum(axis=1) >= hits).mean())
                scores.append(
                    dict(
                        measure=measure,
                        lead=lead,
                        model=model,
                        up=sum(actual),
                        hits=hits,
                        calls=calls,
                        correct=correct.tolist(),
                        annual=correct.reshape(5, 3).sum(axis=1).tolist(),
                        p=p,
                    )
                )
    for r, adj in zip(scores, holm([r["p"] for r in scores]), strict=True):
        r.update(adjusted=adj, flag=r["hits"] > max(r["up"], 15 - r["up"]) and adj < 0.05)
    return dict(monthly=monthly, targets=keys, results=scores)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        with Path(sys.argv[1]).open() as f:
            print(json.dumps(aggregate(csv.DictReader(f)), indent=1))
    else:
        (PUBLIC / "vessels.json").write_text(
            json.dumps(replay(json.loads(INPUT.read_text())), indent=1) + "\n"
        )

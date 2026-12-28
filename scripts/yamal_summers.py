"""Frozen cargo-count check with two independent flow inputs, docs/yamal-summers.md."""

import csv
import json
import sys
from calendar import monthrange
from math import isfinite, prod
from pathlib import Path
from runpy import run_path

from seaice.price_links import holm

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
PANEL = DATA / "yamal-summers.json"
YEARS = range(2018, 2027)
chance = run_path(str(ROOT / "scripts/decade.py"))["chance"]


def read(path):
    return json.loads(path.read_text())


def save(path, data):
    path.write_text(json.dumps(data, indent=1, allow_nan=False) + "\n")


def extract(eurostat, voyages):
    def value(product, t):
        keys = dict(freq="M", siec=product, partner="NO", geo="NL", unit="MIO_M3", time=t)
        index = sum(
            eurostat["dimension"][k]["category"]["index"][keys[k]] * prod(eurostat["size"][i + 1 :])
            for i, k in enumerate(eurostat["id"])
        )
        return eurostat["value"][str(index)]

    asia = {"China", "Hong Kong", "Japan", "Taiwan", "South Korea"}
    seen = set()
    by_month = {}
    for row in voyages:
        if row["from_terminal"] != "Yamal LNG Terminal" or row["voyage"] != "export":
            continue
        key = row["IMO"], row["start_date"]
        if key in seen or not row["to_country"]:
            raise ValueError("Invalid export row")
        seen.add(key)
        t = key[1][:7]
        by_month[t] = by_month.get(t, 0) + int(row["to_country"] in asia)
    counts = {
        2018: [0, 2, 1, 0],
        2019: [0, 1, 3, 4],
        2020: [2, 3, 5, 9],
        2024: [0, 2, 7, 11],
        2025: [0, 1, 5, 5],
        2026: [0, 2, 8, 8],
    }
    result = {}
    for year in YEARS:
        for m in range(5, 9):
            t = f"{year}-{m:02}"
            volume = value("G3000", t) - value("G3200", t)
            if not isfinite(volume) or volume < 0:
                raise ValueError(t)
            result[t] = dict(
                cargo=counts[year][m - 5] if year in counts else by_month[t],
                corridor=volume / monthrange(year, m)[1],
            )
    return result


def sign(x):
    return (x > 0) - (x < 0)


def replay(panel, extra_eu=None):
    eu = read(DATA / "pipeline-history.json")["eu"]
    if extra_eu is not None:
        eu.update(extra_eu)
    ice = {r["month"]: r for r in read(DATA / "network-ice.json")["rows"]}
    with (DATA / "prices.csv").open() as f:
        gas = {r["month"]: float(r["gas_europe"]) for r in csv.DictReader(f) if r["gas_europe"]}
    results = []
    for broad in (False, True):
        rows = []
        diffs = []
        for y in YEARS:
            if broad and extra_eu is None and y in (2019, 2020):
                continue
            diff = 0
            for m in (8, 9, 10):
                month = f"{y}-{m:02}"
                lag = [f"{y}-{m - i:02}" for i in (3, 2)]
                counts = [panel[t]["cargo"] for t in lag]
                flows = [eu[t] if broad else panel[t]["corridor"] for t in lag]
                c = (
                    sum(
                        1 if gas[f"{i}-{m:02}"] > gas[f"{i}-{m - 1:02}"] else -1
                        for i in range(y - 5, y)
                    )
                    / 5
                )
                base = c + sign(flows[0] - flows[1]) / 2
                ships = base + sign(counts[1] - counts[0]) / 2
                full = ships + ice[month]["p"] - ice[month]["usual"]
                calls = [v > 0 for v in (c, base, ships, full)]
                prices = [gas[f"{y}-{m - 1:02}"], gas[month]]
                up = prices[1] > prices[0]
                diff += int(calls[3] == up) - int(calls[1] == up)
                rows.append(
                    dict(month=month, flows=flows, cargo=counts, prices=prices, up=up, calls=calls)
                )
            diffs.append(diff)
        changed = [r for r in rows if r["calls"][1] != r["calls"][3]]
        hits = [sum(r["calls"][i] == r["up"] for r in rows) for i in range(4)]
        results.append(
            dict(
                rows=rows,
                hits=hits,
                p=chance(diffs),
                changes=len(changed),
                wins=sum(r["calls"][3] == r["up"] for r in changed),
            )
        )
    for r, v in zip(results, holm([r["p"] for r in results]), strict=True):
        r["adjusted"] = v
    return results


if __name__ == "__main__":
    if len(sys.argv) > 1:
        with Path(sys.argv[2]).open() as f:
            save(PANEL, extract(read(Path(sys.argv[1])), csv.DictReader(f)))
    out = replay(read(PANEL))
    save(ROOT / "web/public/yamal-summers.json", out)
    print([{k: v for k, v in r.items() if k != "rows"} for r in out])

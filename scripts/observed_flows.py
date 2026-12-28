"""Observed flows, independent of network simulation. See docs/observed-flows.md."""

import csv
import json
import sys
from calendar import monthrange
from datetime import date
from fractions import Fraction
from math import isfinite
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
PANEL = DATA / "observed-flows.json"
SOURCES = ("Norway", "Algeria", "Russia", "Azerbaijan", "Libya", "UK")
ASIA = {"China", "Hong Kong", "Taiwan", "Japan", "South Korea"}
YEARS = range(2021, 2025)


def read(path):
    return json.loads(path.read_text())


def aggregate(daily, voyages):
    days = {}
    for row in daily:
        d = date.fromisoformat(row["date"])
        if d.year not in YEARS or d.month not in range(5, 9):
            continue
        v = row["values"]
        value = sum(v[key] for key in SOURCES)
        if d in days or not isfinite(value) or abs(value + v["LNG"] - v["Total"]) > 0.01:
            raise ValueError(f"Invalid daily flow {d}")
        days[d] = value
    months = {}
    for y in YEARS:
        for m in range(5, 9):
            rates = [days[date(y, m, i)] for i in range(1, monthrange(y, m)[1] + 1)]
            months[f"{y}-{m:02}"] = dict(flow=mean(rates), days=len(rates), asia=0, total=0)
    seen = set()
    for v in voyages:
        if v["from_terminal"] != "Yamal LNG Terminal" or v["voyage"] != "export":
            continue
        key = v["IMO"], v["start_date"]
        if key in seen or not v["to_country"] or not v["end_date"]:
            raise ValueError("Invalid Yamal record")
        seen.add(key)
        target = months.get(v["end_date"][:7])
        if target is not None:
            target["total"] += 1
            target["asia"] += int(v["to_country"] in ASIA)
    if not all(r["total"] for r in months.values()):
        raise ValueError("Missing arrivals")
    return months


def share(row):
    return Fraction(row["asia"], row["total"])


def sign(a):
    return (a > 0) - (a < 0)


def replay(panel):
    departures = read(DATA / "yamal-voyages.json")
    ice = {r["month"]: r for r in read(DATA / "network-ice.json")["rows"]}
    with (DATA / "prices.csv").open() as f:
        prices = {r["month"]: float(r["gas_europe"]) for r in csv.DictReader(f) if r["gas_europe"]}
    rows = []
    for y in YEARS:
        for m in (8, 9, 10):
            t = f"{y}-{m:02}"
            earlier = panel[f"{y}-{m - 3:02}"]
            recent = panel[f"{y}-{m - 2:02}"]
            flow = sign(earlier["flow"] - recent["flow"])
            cargo = sign(share(recent) - share(earlier))
            c = (
                sum(
                    1 if prices[f"{i}-{m:02}"] > prices[f"{i}-{m - 1:02}"] else -1
                    for i in range(y - 5, y)
                )
                / 5
            )
            anomaly = ice[t]["p"] - ice[t]["usual"]
            base = c + (flow + cargo) / 2
            calls = [x > 0 for x in (c, c + anomaly, base, base + anomaly)]
            gas = prices[t] - prices[f"{y}-{m - 1:02}"]
            asia_up = share(departures[t]) > share(departures[f"{y}-{m - 1:02}"])
            rows.append(
                dict(
                    month=t,
                    calls=calls,
                    up=gas > 0,
                    gas=gas,
                    flows=[earlier["flow"], recent["flow"]],
                    shares=[float(share(earlier)), float(share(recent))],
                    ice=anomaly,
                    asiaUp=asia_up,
                )
            )

    def score(group):
        return [sum(r["calls"][i] == r["up"] for r in group) for i in range(4)]

    changed = [r for r in rows if r["calls"][2] != r["calls"][3]]
    wins = sum(r["calls"][3] == r["up"] for r in changed)
    return dict(
        correct=score(rows),
        yearly=[score(rows[i : i + 3]) for i in range(0, 12, 3)],
        wins=wins,
        losses=len(changed) - wins,
        mechanism=sum((r["ice"] > 0) == r["asiaUp"] for r in rows),
        arrivals=sum(r["total"] for r in panel.values()),
        days=sum(r["days"] for r in panel.values()),
        rows=rows,
    )


if __name__ == "__main__":
    if len(sys.argv) > 1:
        with Path(sys.argv[2]).open() as f:
            panel = aggregate(read(Path(sys.argv[1]))["rows"], csv.DictReader(f))
        PANEL.write_text(json.dumps(panel, indent=1, allow_nan=False) + "\n")
    result = replay(read(PANEL))
    print({k: v for k, v in result.items() if k != "rows"})
    (ROOT / "web/public/observed.json").write_text(
        json.dumps(result, indent=1, allow_nan=False) + "\n"
    )

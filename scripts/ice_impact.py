"""Registered exploratory tests, docs/ice-impact.md."""

import csv
import json
import sys
from collections import Counter
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
from runpy import run_path
from statistics import median

from seaice import paths
from seaice.daily import read_table
from seaice.ice_trend import features, probabilities
from seaice.outlook import observed
from seaice.price_links import holm

DATA = paths.ROOT / "data"
PUBLIC = paths.ROOT / "web/public"
INPUT = DATA / "asia-duration.json"
SCRIPTS = paths.ROOT / "scripts"
chance = run_path(str(SCRIPTS / "decade.py"))["chance"]
normal = run_path(str(SCRIPTS / "monthly_signal.py"))["normal"]
asia = run_path(str(SCRIPTS / "vessels.py"))["ASIA"]
DAY = timedelta(days=1)


def read(p):
    return json.loads(p.read_text())


def save(p, x):
    p.write_text(json.dumps(x, indent=1, allow_nan=False) + "\n")


def extract(rows):
    trips = []
    seen = set()
    for r in rows:
        if (
            r["voyage"] != "export"
            or r["from_terminal"] != "Yamal LNG Terminal"
            or r["to_country"] not in asia
        ):
            continue
        start = date.fromisoformat(r["start_date"])
        if not (2020 <= start.year <= 2024 and 7 <= start.month <= 11):
            continue
        end = date.fromisoformat(r["end_date"])
        key = r["IMO"], start
        if key in seen or end < start:
            raise ValueError(key)
        seen.add(key)
        trips.append(dict(day=str(start), days=(end - start).days, country=r["to_country"]))
    return sorted(trips, key=lambda r: r["day"])


def comparable(trip, trips):
    d = date.fromisoformat(trip["day"])
    refs = []
    for old in trips:
        a = date.fromisoformat(old["day"])
        if (
            a.year < d.year
            and a + DAY * old["days"] < d
            and old["country"] == trip["country"]
            and abs((a.replace(year=d.year) - d).days) <= 31
        ):
            refs.append(old["days"])
    return median(refs) if len(refs) >= 3 else None


def score(rows):
    diffs = Counter()
    wins = losses = base = 0
    for r in rows:
        b = int(r["actual"] == r["base"])
        hit = int(r["actual"] == r["ice"])
        diffs[r["day"][:4]] += hit - b
        base += b
        wins += int(hit > b)
        losses += int(hit < b)
    if not diffs:
        raise ValueError("No eligible outcomes")
    return dict(
        rows=rows,
        base=base,
        hits=base + wins - losses,
        wins=wins,
        losses=losses,
        years=list(diffs),
        p=chance(list(diffs.values())),
    )


def duration(trips):
    valid = {r.day: r for r in read_table(paths.DAILY_TABLE) if observed(r) and r.final}
    examples = {t: features(valid, t - 9 * DAY, t) for t in valid if t.year <= 2024}
    rows = []
    skipped = 0
    for y in range(2021, 2025):
        eligible = []
        for r in trips:
            if int(r["day"][:4]) != y:
                continue
            ref = comparable(r, trips)
            if ref is None:
                skipped += 1
                continue
            eligible.append((r, ref, date.fromisoformat(r["day"]) + 7 * DAY))
        if not eligible:
            continue
        targets = sorted({t for _, _, t in eligible})
        if any(examples.get(t) is None for t in targets):
            raise ValueError("Incomplete ice")
        prob = probabilities(valid, examples, y, targets)
        for r, ref, t in eligible:
            history = {k: v.open for k, v in valid.items() if k <= t - 15 * DAY}
            anomaly = prob[t] - normal(history, t - 7 * DAY, t)
            rows.append(
                dict(
                    **r,
                    usual=ref,
                    actual=r["days"] > ref + 2,
                    base=False,
                    ice=anomaly < 0,
                    anomaly=anomaly,
                )
            )
    result = score(rows)
    return dict(
        **result,
        skipped=skipped,
        slow=sum(r["actual"] for r in rows),
        detected=sum(r["actual"] and r["ice"] for r in rows),
        falseAlarms=sum(not r["actual"] and r["ice"] for r in rows),
    )


def monthly(directions, start, sign, values=None):
    ice = read(DATA / "gas-ice.json")
    rows = []
    for y in range(start, 2027):
        for m in (8, 9, 10):
            t = f"{y}-{m:02}"
            prior = [directions[k] for i in range(y - 5, y) if (k := f"{i}-{m:02}") in directions]
            if not prior:
                raise ValueError(t)
            base = sum(prior) > len(prior) / 2
            call = sign * ice[t] > 0 if ice[t] != 0 else base
            r = dict(day=t, actual=directions[t], ice=call, base=base, anomaly=ice[t])
            if values is not None:
                r["levels"] = [float(values[f"{y}-{j:02}"]) for j in (m - 1, m)]
            rows.append(r)
    return score(rows)


def spread(left, right):
    with paths.PRICES.open() as f:
        values = {
            r["month"]: Decimal(r[left]) - Decimal(r[right])
            for r in csv.DictReader(f)
            if r[left] and r[right]
        }
    changes = {
        f"{y}-{m:02}": values[f"{y}-{m:02}"] > values[f"{y}-{m - 1:02}"]
        for y in range(2013, 2027)
        for m in (8, 9, 10)
    }
    return monthly(changes, 2018, -1 if left == "gas_asia" else 1, values)


def from_chart(points):
    return {
        f"2026-{m:02}": a > b
        for m, (a, b) in enumerate(zip(points[:-1], points[1:], strict=True), 8)
    }


def run():
    charter = read(PUBLIC / "charters.json")["months"]
    charter.update(from_chart([269.16, 280.08, 285.60, 284.64]))
    reports = {f"{y}-{m:02}": False for y in (2024, 2025) for m in (8, 9, 10)}
    reports.update(from_chart([194.76, 195.24, 194.88, 194.40]))
    result = dict(
        duration=duration(read(INPUT)),
        charter=monthly(charter, 2020, -1),
        asia=spread("gas_asia", "gas_europe"),
        us=spread("gas_europe", "gas_us"),
    )
    for r, adjusted in zip(result.values(), holm([r["p"] for r in result.values()]), strict=True):
        r["adjusted"] = adjusted
    result["cost"] = monthly(reports, 2025, -1)
    del result["cost"]["p"]
    return result


if __name__ == "__main__":
    if len(sys.argv) > 1:
        with Path(sys.argv[1]).open() as f:
            save(INPUT, extract(csv.DictReader(f)))
    results = run()
    for k, v in results.items():
        print(k, len(v["rows"]), {key: x for key, x in v.items() if key != "rows"})
    save(PUBLIC / "ice-impact.json", results)

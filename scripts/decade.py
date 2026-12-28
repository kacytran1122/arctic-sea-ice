"""Paired pipeline checks. See docs/decade.md for the fixed design."""

import csv
import json
import sys
from calendar import monthrange
from collections import Counter
from math import isfinite, prod
from pathlib import Path

from seaice.price_links import holm

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "web/public"
DATA = ROOT / "data"
PANEL = DATA / "pipeline-history.json"
EU = tuple(y for y in range(2014, 2027) if y not in (2019, 2020))
UK = tuple(range(2004, 2027))


def read(path):
    return json.loads(path.read_text())


def save(path, obj):
    path.write_text(json.dumps(obj, indent=1, allow_nan=False) + "\n")


def extract(eurostat, workbook):
    from openpyxl import load_workbook

    def value(key, product, t):
        indexes = dict(freq="M", siec=product, partner=key, unit="MIO_M3", geo="EU27_2020", time=t)
        i = sum(
            eurostat["dimension"][k]["category"]["index"][indexes[k]]
            * prod(eurostat["size"][j + 1 :])
            for j, k in enumerate(eurostat["id"])
        )
        return eurostat["value"][str(i)]

    eu = {}
    for y in EU:
        for m in range(5, 9):
            t = f"{y}-{m:02}"
            volumes = [
                value(k, "G3000", t) - value(k, "G3200", t)
                for k in ("NO", "DZ", "RU", "AZ", "LY", "UK")
            ]
            if not all(isfinite(v) and v >= 0 for v in volumes):
                raise ValueError(t)
            eu[t] = sum(volumes) / monthrange(y, m)[1]
    book = load_workbook(workbook, read_only=True, data_only=True)
    sheet = book["Month (mcm)"]
    assert sheet["G6"].value.strip() == "Total pipeline"
    uk = {}
    for row in sheet.iter_rows(min_row=8, values_only=True):
        y, m, v = row[1], row[2], row[6]
        if y in UK and m in range(5, 9):
            t = f"{y}-{m:02}"
            if t in uk or not isfinite(v) or v < 0:
                raise ValueError(t)
            uk[t] = v / monthrange(y, m)[1]
    book.close()
    return {"eu": eu, "uk": uk}


def chance(diffs):
    dist = Counter({0: 1})
    for d in diffs:
        updated = Counter()
        for total, n in dist.items():
            updated[total + d] += n
            updated[total - d] += n
        dist = updated
    return sum(count for total, count in dist.items() if total >= sum(diffs)) / 2 ** len(diffs)


def audit(rows):
    yearly = []
    for i in range(0, len(rows), 3):
        block = rows[i : i + 3]
        year = block[0]["month"][:4]
        assert [r["month"] for r in block] == [year + "-" + m for m in ("08", "09", "10")]
        yearly.append(
            dict(
                year=int(year),
                hits=[sum(r["calls"][j] == r["up"] for r in block) for j in range(3)],
            )
        )
    diff = [r["hits"][2] - r["hits"][1] for r in yearly]
    changes = [r for r in rows if r["calls"][1] != r["calls"][2]]
    return dict(
        yearly=yearly,
        n=len(rows),
        hits=[sum(r["hits"][j] for r in yearly) for j in range(3)],
        changed=len(changes),
        wins=sum(r["calls"][2] == r["up"] for r in changes),
        p=chance(diff),
    )


def calls(years, pipe):
    with (DATA / "prices.csv").open() as f:
        prices = {r["month"]: float(r["gas_europe"]) for r in csv.DictReader(f) if r["gas_europe"]}
    ice = {r["month"]: r for r in read(DATA / "network-ice.json")["rows"]}
    rows = []
    for year in years:
        for m in (8, 9, 10):
            t = f"{year}-{m:02}"
            delta = pipe[f"{year}-{m - 2:02}"] - pipe[f"{year}-{m - 3:02}"]
            c = (
                sum(
                    1 if prices[f"{y}-{m:02}"] > prices[f"{y}-{m - 1:02}"] else -1
                    for y in range(year - 5, year)
                )
                / 5
            )
            base = c + ((delta < 0) - (delta > 0)) / 2
            rows.append(
                dict(
                    month=t,
                    up=prices[t] > prices[f"{year}-{m - 1:02}"],
                    calls=[c > 0, base > 0, base + ice[t]["p"] - ice[t]["usual"] > 0],
                )
            )
    return rows


def run():
    panel = read(PANEL)
    prev = read(PUBLIC / "observed.json")["rows"]
    original = audit(
        [dict(month=r["month"], calls=[r["calls"][j] for j in (0, 2, 3)], up=r["up"]) for r in prev]
    )
    eu = calls(EU, panel["eu"])
    results = [original, audit(eu), audit(calls(UK, panel["uk"]))]
    for r, p in zip(results, holm([r["p"] for r in results]), strict=True):
        r["adjusted"] = p
    extra = audit([r for r in eu if not 2021 <= int(r["month"][:4]) <= 2024])
    return dict(results=results, outside=dict(n=extra["n"], hits=extra["hits"]))


if __name__ == "__main__":
    if len(sys.argv) > 1:
        save(PANEL, extract(read(Path(sys.argv[1])), sys.argv[2]))
    report = run()
    save(PUBLIC / "decade.json", report)
    print(
        [{k: v for k, v in r.items() if k != "yearly"} for r in report["results"]],
        report["outside"],
    )

"""Annual mechanism checks. See docs/yamal-chain.md for inputs and frozen rules."""

import csv
import json
import re
import sys
from datetime import date
from decimal import Decimal
from pathlib import Path
from runpy import run_path

ROOT = Path(__file__).resolve().parents[1]
YEARS = range(2019, 2026)
EUROPE = {"Belgium", "France", "Spain", "Netherlands", "United Kingdom", "Portugal", "Gibraltar"}
ASIA = {"China", "Hong Kong", "Taiwan", "Japan", "South Korea"}


def destinations(rows):
    seen = set()
    counts = {y: [0, 0] for y in range(2020, 2025)}
    for r in rows:
        if r["from_terminal"] != "Yamal LNG Terminal" or r["voyage"] != "export":
            continue
        key = r["IMO"], r["start_date"]
        y = int(key[1][:4])
        dest = r["to_country"]
        if key in seen or dest not in ASIA | EUROPE or not key[0]:
            raise ValueError(key)
        seen.add(key)
        counts[y][int(dest in EUROPE)] += 1
    if not all(all(v) for v in counts.values()):
        raise ValueError("Missing destination coverage")
    return counts


def ice(rows):
    out = {}
    for y in YEARS:
        season = [r for r in rows if f"{y}-06-01" <= r["day"] <= f"{y}-11-30" and r["final"] == "1"]
        if len({r["day"] for r in season}) != 183 or len(season) != 183:
            raise ValueError(y)
        june = (
            sum(
                Decimal(r[k])
                for r in season
                if r["day"][5:7] == "06"
                for k in ("kara", "laptev", "east_siberian", "chukchi")
            )
            / 120
        )
        first = min(r["day"][5:] for r in season if r["open"] == "1")
        out[y] = (june, date.fromisoformat("2001-" + first).timetuple().tm_yday)
    return out


def monthly_prices(html):
    spreads = run_path(str(ROOT / "scripts/acer_spread.py"))["parse"](html)
    ttf = {}
    for row in re.findall(r"<tr\b[^>]*>(.*?)</tr>", html, re.S):
        cells = re.findall(r'<td data-order="([^"]+)"', row)
        if cells and cells[0][:7] in spreads:
            ttf[cells[0][:7]] = Decimal(cells[1])
    return ttf, spreads


def markets(html):
    ttf, spreads = monthly_prices(html)
    return {
        y: tuple(sum(s[f"{y}-{m:02}"] for m in range(1, 13)) / 12 for s in (ttf, spreads))
        for y in YEARS
    }


def imports(directory):
    annual = json.loads((directory / "annual").read_text())
    for k, v in dict(freq="A", partner="RU", geo="EU27_2020", siec="G3200").items():
        if annual["dimension"][k]["category"]["index"] != {v: 0}:
            raise ValueError(k)
    if (
        annual["id"] != ["freq", "siec", "partner", "unit", "geo", "time"]
        or annual["dimension"]["unit"]["category"]["index"]["MIO_M3"] != 0
    ):
        raise ValueError("Unexpected Eurostat units")
    out = {
        y: annual["value"][str(annual["dimension"]["time"]["category"]["index"][str(y)])]
        for y in range(2019, 2025)
    }
    lookup, _ = run_path(str(ROOT / "scripts/eu_nine.py"))["source"](directory, "RU")
    out[2025] = round(
        sum(lookup("EU27_2020", "RU", "G3200", f"2025-{m:02}") for m in range(1, 13)), 3
    )
    return out


def checks(a, b):
    expected = [
        (new - old) * sign > 0
        for old, new, sign in zip(a, b, [-1, -1, 1, -1, -1, 1, -1], strict=True)
    ]
    return [
        expected[j] if expected[i] else None
        for i, j in [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (4, 6)]
    ]


def run(sat, ais, vol, price):
    result = []
    for y in range(2020, 2026):
        source, ships = (
            ("Oxford", {2019: [3, 15], 2020: [4.2, 14.5]})
            if y == 2020
            else ("CHNL", {2024: [41, 227], 2025: [64 - 26, 206 - 3]})
            if y == 2025
            else ("LNG-T3", ais)
        )
        a, b = [(*sat[t], *ships[t], vol[t], *price[t]) for t in (y - 1, y)]
        hits = checks(a, b)
        result.append(
            dict(
                year=y,
                source=source,
                ice=[round(float(v[0]), 3) for v in (a, b)],
                opening=[a[1], b[1]],
                asia=[a[2], b[2]],
                europe=[a[3], b[3]],
                imports=[a[4], b[4]],
                ttf=round(float(b[5] - a[5]), 4),
                spread=round(float(b[6] - a[6]), 4),
                hits=hits,
            )
        )
    return result


if __name__ == "__main__":
    d = Path(sys.argv[1])
    with (ROOT / "data/daily.csv").open() as f, Path(sys.argv[2]).open() as g:
        result = run(
            ice(list(csv.DictReader(f))),
            destinations(csv.DictReader(g)),
            imports(d),
            markets((d / "acer").read_text()),
        )
    (ROOT / "web/data/yamal-chain.json").write_text(
        json.dumps(result, indent=1, allow_nan=False) + "\n"
    )
    for row in result:
        print(row)

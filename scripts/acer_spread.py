"""Monthly paired test, frozen in docs/acer-spread.md. Input is ACER's public HTML."""

import json
import re
import sys
from decimal import Decimal
from pathlib import Path
from runpy import run_path

ROOT = Path(__file__).resolve().parents[1]
score = run_path(str(ROOT / "scripts/ice_impact.py"))["score"]
months = [f"{y}-{m:02}" for y in range(2019, 2026) for m in range(1, 13)]


def parse(html):
    headings = re.findall(r"<th\b[^>]*>(\w+ price, EUR/MWh)</th>", html)
    if headings != [f"{s} price, EUR/MWh" for s in ("TTF", "HH", "JKM")]:
        raise ValueError("Check ACER units and columns")
    spreads = {}
    for row in re.findall(r"<tr\b[^>]*>(.*?)</tr>", html, re.S):
        cells = re.findall(r'<td data-order="([^"]+)"', row)
        if not cells or cells[0][:7] not in months:
            continue
        stamp, ttf, _, jkm = cells
        key = stamp[:7]
        if key in spreads or stamp[7:10] != "-01":
            raise ValueError(key)
        a, b = Decimal(ttf), Decimal(jkm)
        if not (a.is_finite() and b.is_finite()):
            raise ValueError(key)
        spreads[key] = b - a
    if set(months) != set(spreads):
        raise ValueError("Need 84 distinct months")
    return spreads


def run(series, ice):
    def higher(y, m):
        return series[f"{y}-{m:02}"] > series[f"{y}-{m - 1:02}"]

    rows = []
    for y in range(2020, 2026):
        for m in (8, 9, 10):
            day = f"{y}-{m:02}"
            past = [higher(i, m) for i in range(max(2019, y - 5), y)]
            base = sum(past) > len(past) / 2
            anomaly = ice[day]
            call = anomaly < 0 if anomaly else base
            rows.append(dict(day=day, actual=higher(y, m), ice=call, base=base, anomaly=anomaly))
    return dict(**score(rows), spread={m: float(round(series[m], 4)) for m in months})


if __name__ == "__main__":
    result = run(
        parse(Path(sys.argv[1]).read_text()), json.loads((ROOT / "data/gas-ice.json").read_text())
    )
    (ROOT / "web/data/acer-spread.json").write_text(
        json.dumps(result, allow_nan=False, indent=1) + "\n"
    )
    print({k: v for k, v in result.items() if k not in ("rows", "spread")})

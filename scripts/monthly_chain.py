"""Frozen monthly tests in docs/monthly-chain.md. Raw inputs stay local."""

import csv
import json
import sys
from calendar import monthrange
from pathlib import Path
from runpy import run_path

import numpy as np
from scipy.stats import t

ROOT = Path(__file__).resolve().parents[1]
annual = run_path(str(ROOT / "scripts/yamal_chain.py"))
eu = run_path(str(ROOT / "scripts/eu_nine.py"))
MONTHS = [f"{y}-{m:02}" for y in annual["YEARS"] for m in range(1, 13)]


def voyages(rows):
    annual["destinations"](rows)
    panel = {m: dict(asia=0, europe=0, total=0, asian_volume=0, volume=0) for m in MONTHS[12:72]}
    for r in rows:
        if r["from_terminal"] != "Yamal LNG Terminal" or r["voyage"] != "export":
            continue
        v = int(r["amount_cmb"])
        if v <= 0:
            raise ValueError("Missing volume")
        a = r["to_country"] in annual["ASIA"]
        b = panel[r["start_date"][:7]]
        b["asia" if a else "europe"] += 1
        b["total"] += 1
        b["volume"] += v
        b["asian_volume"] += v * a
    if any(not b["total"] for b in panel.values()):
        raise ValueError("Missing month")
    for m, a, e, n in zip(
        MONTHS[72:],
        [0, 0, 0, 0, 0, 1, 5, 5, 9, 12, 6, 0],
        [20, 20, 20, 18, 18, 18, 13, 9, 13, 13, 19, 22],
        [25, 23, 26, 23, 23, 23, 19, 14, 22, 25, 25, 22],
        strict=True,
    ):
        panel[m] = dict(asia=a, europe=e, total=n)
    return panel


def inputs(d, file):
    with file.open() as f:
        ships = voyages(list(csv.DictReader(f)))
    with (ROOT / "data/daily.csv").open() as f:
        days = list(csv.DictReader(f))
    ttf, spread = annual["monthly_prices"]((d / "acer").read_text())
    lookup, _ = eu["source"](d, "RU")
    panel = []
    for m in MONTHS:
        v = lookup("EU27_2020", "RU", "G3200", m)
        rebuilt = v is None
        if rebuilt:
            cell, partners = eu["source"](d, "all" + m)
            for k in eu["MEMBERS"]:
                total = cell(k, "TOTAL", "G3200", m) or 0
                parts = sum(cell(k, p, "G3200", m) or 0 for p in partners if p != "TOTAL")
                if abs(total - parts) > 0.01:
                    raise ValueError((m, k))
            v = eu["national"](cell, "RU", "G3200", m)
        rows = [r for r in days if r["day"][:7] == m and r["final"] == "1"]
        if len({r["day"] for r in rows}) != monthrange(int(m[:4]), int(m[5:]))[1] or v <= 0:
            raise ValueError(m)
        ice = np.mean(
            [float(r[k]) for r in rows for k in ("kara", "laptev", "east_siberian", "chukchi")]
        )
        panel.append(
            dict(
                month=m,
                ice=float(ice),
                days=sum(int(r["open"]) for r in rows),
                imports=round(v, 6),
                rebuilt=rebuilt,
                ttf=float(ttf[m]),
                spread=float(spread[m]),
                **ships.get(m, {}),
            )
        )
    return panel


def fit(panel, x, y, scale, control="total", *, comparisons=1, extra=()):
    def col(key):
        return np.array([r[key] for r in panel], float)

    year = np.array([int(r["month"][:4]) for r in panel])
    month = np.array([int(r["month"][5:]) for r in panel])
    groups = np.unique(year)
    cols = [col(x) / scale, np.ones(len(panel))]
    for ids in (year, month):
        cols.extend(ids == i for i in np.unique(ids)[1:])
    if control:
        cols.append(col(control) / np.mean(col(control)))
    cols.extend(col(key) / np.std(col(key)) for key in extra)
    design = np.column_stack(cols)
    n, k = design.shape
    outcome = col(y)
    if np.linalg.matrix_rank(design) != k or not np.isfinite(outcome).all():
        raise ValueError("Invalid panel")
    inverse = np.linalg.pinv(design)
    beta = inverse @ outcome
    error = outcome - design @ beta
    sums = [(inverse[0] * error)[year == g].sum() for g in groups]
    g = len(groups)
    se = np.linalg.norm(sums) * np.sqrt(g / (g - 1) * (n - 1) / (n - k))
    bound = t.ppf(1 - 0.025 / comparisons, g - 1) * se
    return [round(float(i), 6) for i in (beta[0], beta[0] - bound, beta[0] + bound)]


def run(panel):
    if [r["month"] for r in panel] != MONTHS:
        raise ValueError("Need 84 ordered months")
    specs = [
        ("ice", "days", -10),
        ("days", "asia", 1),
        ("asia", "europe", 1),
        ("europe", "imports", -1),
        ("imports", "ttf", -100),
        ("imports", "spread", -100),
        ("asia", "imports", 1),
    ]
    return dict(
        steps=[fit(panel[12:], *spec) for spec in specs],
        volume=fit(panel[12:72], "asian_volume", "imports", 100000, "volume"),
        context=[fit(panel, *specs[i], control=None) for i in [0, 4, 5]],
        months=[
            {k: round(v, 4) if isinstance(v, float) else v for k, v in r.items() if k != "ttf"}
            for r in panel
        ],
    )


if __name__ == "__main__":
    data = run(inputs(Path(sys.argv[1]), Path(sys.argv[2])))
    print({k: v for k, v in data.items() if k != "months"})
    (ROOT / "web/data/monthly-chain.json").write_text(
        json.dumps(data, indent=1, allow_nan=False) + "\n"
    )

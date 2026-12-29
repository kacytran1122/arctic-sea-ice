"""Prespecified month-ahead association checks. See docs/yamal-lags.md."""

import json
import sys
from pathlib import Path
from runpy import run_path

ROOT = Path(__file__).resolve().parents[1]
study = run_path(str(ROOT / "scripts/monthly_chain.py"))


def paired(panel, h, volume):
    if [r["month"] for r in panel] != study["MONTHS"] or h not in (1, 2, 3):
        raise ValueError("Expected complete monthly series and registered horizon")
    return [
        dict(r, **{k: panel[i + h][k] - r[k] for k in ("imports", "ttf")})
        for i, r in enumerate(panel)
        if 12 <= i < (72 if volume else len(panel) - h)
    ]


def horizon(panel, h, volume):
    rows = paired(panel, h, volume)
    x, scale, total = ("asian_volume", 100000, "volume") if volume else ("asia", 1, "total")

    def estimate(y):
        args = rows, x, y, scale, total
        mid, lo, hi = study["fit"](*args)
        _, low, high = study["fit"](*args, comparisons=6)
        return dict(mid=mid, lo=lo, hi=hi, low=low, high=high)

    imports, ttf = estimate("imports"), estimate("ttf")
    return dict(
        h=h,
        n=len(rows),
        end=rows[-1]["month"],
        imports=imports,
        ttf=ttf,
        supported=imports["high"] < 0 and ttf["low"] > 0,
    )


def run(panel):
    return {
        key: [horizon(panel, h, key == "volume") for h in (1, 2, 3)]
        for key in ("voyages", "volume")
    }


if __name__ == "__main__":
    data = ROOT / "web/data"
    panel = study["inputs"](Path(sys.argv[1]), Path(sys.argv[2]))
    if study["run"](panel) != json.loads((data / "monthly-chain.json").read_text()):
        raise ValueError("Monthly study differs from archive")
    result = run(panel)
    (data / "yamal-lags.json").write_text(json.dumps(result, indent=1, allow_nan=False) + "\n")
    print(result)

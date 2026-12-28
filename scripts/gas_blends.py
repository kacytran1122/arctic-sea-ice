"""Seasonal vote combinations registered in docs/gas-blends.md."""

import json
from pathlib import Path
from runpy import run_path

import numpy as np

study = run_path(str(Path(__file__).with_name("gas_models.py")))
PUBLIC = study["ROOT"] / "web/public"


def vote(rises, calls):
    return rises + 2 * np.asarray(calls, dtype=int) >= 4


def replay():
    old = json.loads((PUBLIC / "gas-models.json").read_text())
    months, y, _, targets = study["inputs"]()
    rises = np.array([sum(y[t - 12 * k] > 0 for k in range(1, 6)) for t in targets])
    if (
        [months[t] for t in targets] != old["months"]
        or (y[targets] > 0).tolist() != old["actual"]
        or (rises >= 3).tolist() != old["calendar"]
        or old["baseline"] != 45
    ):
        raise ValueError("Frozen gas panel mismatch")
    forecasts = {}
    for row in old["results"]:
        for ice, key in [(False, "plain"), (True, "ice")]:
            calls = row[key]["calls"]
            if (
                len(calls) != 69
                or sum(a == b for a, b in zip(calls, old["actual"], strict=True))
                != row[key]["hits"]
            ):
                raise ValueError("Invalid archived calls")
            forecasts[row["name"], ice] = vote(rises, calls)
    report = study["evaluate"](months, y, targets, forecasts)
    report["rises"] = rises.tolist()
    for r in report["results"]:
        for k in ("plain", "ice"):
            r[k]["beatsCalendar"] = r[k]["vsCalendar"]["interval"][0] > 0
    return report


if __name__ == "__main__":
    result = replay()
    (PUBLIC / "gas-blends.json").write_text(json.dumps(result, indent=1) + "\n")
    for r in result["results"]:
        print(
            r["name"],
            r["plain"]["hits"],
            r["ice"]["hits"],
            r["plain"]["vsCalendar"],
            r["ice"]["vsCalendar"],
            r["extra"],
        )

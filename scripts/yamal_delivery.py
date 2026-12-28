"""Separate departure-to-delivery replay. See docs/yamal-delivery.md."""

import json
from datetime import date
from pathlib import Path
from runpy import run_path

ROOT = Path(__file__).resolve().parents[1]
duration = run_path(str(ROOT / "scripts/yamal_duration.py"))
read = duration["read"]


def interval(e, history):
    start = date.fromisoformat(e["departure"])
    end = date.fromisoformat(e["delivery"])
    if (
        not e.get("reviewedSameCargo")
        or not e["terminal"]
        or not e["cargo"]
        or not e["source"]
        or e["source"] == e["cargo"]
        or e["country"] not in duration["impact"]["asia"]
        or len(e["imo"]) != 7
        or not e["imo"].isdigit()
        or not e["voyage"].startswith(str(start)[:7] + " ")
        or end <= start
        or (e.get("call") and not start < date.fromisoformat(e["call"]) < end)
    ):
        raise ValueError("Invalid delivery evidence")
    row = dict(
        voyage=e["voyage"],
        imo=e["imo"],
        day=str(start),
        delivery=str(end),
        country=e["country"],
        days=(end - start).days,
    )
    median = duration["impact"]["comparable"](row, history)
    if median is not None:
        row.update(usual=median, slow=row["days"] > median + 2)
    return row


def build():
    cohort = [
        r["voyage"]
        for r in read("web/data/yamal-duration.json")["rows"]
        if r["status"] == "missing"
    ]
    if len(cohort) != 34 or len(set(cohort)) != 34:
        raise ValueError("Expected the frozen 34 missing voyages")
    history = read("data/asia-duration.json")
    matched = {}
    seen = set()
    for e in read("web/data/ais-supplement.json"):
        if not e.get("delivery"):
            continue
        key = e["imo"], e["departure"]
        name = e["voyage"]
        if key in seen or name in matched or name not in cohort:
            raise ValueError("Duplicate or outside cohort")
        seen.add(key)
        matched[name] = interval(e, history)
    cases = [r for r in matched.values() if "slow" in r]
    duration["predict"](cases)
    totals = duration["score"](cases)
    return dict(
        eligible=len(cohort),
        unmatched=[k for k in cohort if k not in matched],
        matches=list(matched.values()),
        score=totals,
        detection=totals["detected"] / totals["slow"] if totals["slow"] else None,
    )


if __name__ == "__main__":
    result = build()
    print(result["matches"], result["score"], result["detection"])
    (ROOT / "web/data/yamal-delivery.json").write_text(
        json.dumps(result, indent=1, allow_nan=False) + "\n"
    )

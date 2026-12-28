"""Frozen exploratory replay. See docs/voyage-alerts.md."""

import json
from collections import Counter
from datetime import date
from runpy import run_path

from seaice import paths

ROOT = paths.ROOT
WEB = ROOT / "web/public"
ARC7 = set(
    "9737187 9768368 9750696 9768370 9768394 9768382 9750713 9750701 "
    "9750658 9750749 9750660 9750725 9768526 9750737 9750672".split()
)
REPORTS = ["2021-06-14", "2022-07-10", "2023-06-09", "2024-06-24"]


def enrich(row):
    d = date.fromisoformat(row["day"])
    report = next((s for s in REPORTS if 1 <= (d - date.fromisoformat(s)).days <= 30), None)
    arc = row["imo"] in ARC7
    h, u, w = row["thickness"], row["east"], row["wind"]
    clear = arc and not report and None not in (h, u, w) and h < 0.5 and u > -0.1 and w < 8
    return dict(**row, arc7=arc, report=report, clear=clear)


def replay():
    baseline = json.loads((WEB / "ice-impact.json").read_text())["duration"]["rows"]
    conditions = json.loads((ROOT / "data/voyage-conditions.json").read_text())
    rows = []
    delta = Counter()
    tp = fp = 0
    for b, c in zip(baseline, conditions, strict=True):
        if any(b[k] != c[k] for k in ("day", "days", "country")):
            raise ValueError("Voyage order changed")
        r = enrich(c)
        alert = b["ice"] and not r["clear"]
        tp += int(alert and b["actual"])
        fp += int(alert and not b["actual"])
        delta[b["day"][:4]] += int(alert == b["actual"]) - int(b["ice"] == b["actual"])
        rows.append(dict(**r, alert=alert))
    chance = run_path(str(ROOT / "scripts/decade.py"))["chance"]
    return dict(
        rows=rows,
        detected=tp,
        falseAlarms=fp,
        precision=tp / (tp + fp) if tp + fp else None,
        net=delta,
        p=chance(delta.values()),
    )


if __name__ == "__main__":
    result = replay()
    (WEB / "voyage-alerts.json").write_text(json.dumps(result, indent=1) + "\n")
    print({k: v for k, v in result.items() if k != "rows"})
    print(Counter((r["arc7"], r["clear"], bool(r["report"])) for r in result["rows"]))

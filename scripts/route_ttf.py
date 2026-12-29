"""Matched operational IMS replay and prospective monthly ledger."""

import json
from pathlib import Path
from runpy import run_path

ROOT = Path(__file__).resolve().parents[1]
old = run_path(str(ROOT / "scripts/dated_ttf.py"))
shift = old["shift"]
prepare = old["prepare"]
predict = old["predict"]


def read(name):
    return json.loads((ROOT / "data" / name).read_text())


def inputs():
    panel = old["extended"](read("ttf-releases.json"), read("ttf-supplement.json"))
    gas = read("route-gas.json")
    return panel, dict(
        ttf=panel["ttf"] | gas["ttf"],
        septemberPct=panel["septemberPct"] | gas["septemberPct"],
        ice=read("ims-route.json"),
    )


def features(panel, route, target, issue=None):
    if target < "2026-01":
        matched = prepare(panel, target)
        if "gap" in matched:
            return dict(target=target, cutoff=matched["cutoff"], gap="Excluded from matched sample")
    row = prepare(route, target, issue=issue, inputs_only=True)
    if "features" in row:
        last = row["iceMonth"]
        prior = shift(last, -12)
        row.update(
            cover=route["ice"][last]["value"],
            priorCover=route["ice"][prior]["value"],
            priorDate=route["ice"][prior]["date"],
        )
    return row


def replay(panel, route, until="2026-12"):
    history, rows = [], []
    target = "2012-01"
    while target <= until:
        row = features(panel, route, target)
        if "gap" not in row:
            call = predict(history, row) if target >= "2015-01" else None
            label = old["outcome"](route, target, shift(target, -1))
            if "actual" in label:
                history.append(row | label)
                if call and "gap" not in call:
                    call.update(label)
            else:
                if call:
                    call["gap"] = "Awaiting GME release"
        else:
            call = row
        if call and target >= "2015-01":
            rows.append(call)
        target = shift(target, 1)
    return rows, history


def issue_call(panel, route, history, target, now):
    row = features(panel, route, target, now.date().isoformat())
    if "gap" in row or row["iceMonth"] != row["priceMonth"] and not row["iceMonth"].endswith("-08"):
        raise ValueError("Required monthly input missing")
    return predict(history, row) | dict(issued=now.isoformat())


def save(path, data):
    path.write_text(json.dumps(data, indent=1, allow_nan=False) + "\n")


if __name__ == "__main__":
    panel, route = inputs()
    rows, history = replay(panel, route)
    for name, part in [("route", rows[:132]), ("route-2026", rows[132:])]:
        result = old["summarize"](part)
        print(name, {k: v for k, v in result.items() if k != "rows"})
        save(ROOT / f"web/data/{name}-ttf.json", result)

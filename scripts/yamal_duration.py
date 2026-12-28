"""Locked duration replay. See docs/yamal-duration.md."""

import json
from datetime import date, timedelta
from pathlib import Path
from runpy import run_path

from seaice import paths
from seaice.daily import read_table
from seaice.ice_trend import features, probabilities
from seaice.outlook import observed

ROOT = Path(__file__).resolve().parents[1]
impact = run_path(str(ROOT / "scripts/ice_impact.py"))
DAY = timedelta(days=1)


def read(path):
    return json.loads((ROOT / path).read_text())


def match(row, evidence, history):
    voyage = row["voyage"]
    if not row["inSeason"]:
        return {"status": "excluded"}
    if voyage not in evidence:
        return {"status": "missing"}
    e = evidence[voyage]
    if not (
        e["source"]
        and e["terminal"]
        and e["country"] in impact["asia"]
        and len(e["imo"]) == 7
        and e["imo"].isdigit()
    ):
        raise ValueError(voyage)
    end = date.fromisoformat(e["arrival"])
    if e.get("linkedSource"):
        start = date.fromisoformat(e["departure"])
        status = "confirmed"
    else:
        if (
            len(row["leads"]) != 1
            or row["leads"][0]["imo"] != e["imo"]
            or end >= date.fromisoformat(e["nextSabetta"])
        ):
            raise ValueError("Ambiguous match")
        start = date.fromisoformat(row["leads"][0]["departed"][:10])
        status = "provisional"
    if end <= start or str(start)[:7] != voyage[:7]:
        raise ValueError("Invalid dates")
    trip = dict(day=str(start), country=e["country"], days=(end - start).days)
    usual = impact["comparable"](trip, history)
    if usual is None:
        return dict(status="noHistory", **trip)
    return dict(
        status=status,
        **trip,
        usual=usual,
        slow=trip["days"] > usual + 2,
        arrival=str(end),
        terminal=e["terminal"],
        source=e["source"],
        imo=e["imo"],
    )


def predict(rows):
    if not rows:
        return
    valid = {
        r.day: r
        for r in read_table(paths.DAILY_TABLE)
        if observed(r) and r.final and r.day.year <= 2026
    }
    targets = [date.fromisoformat(r["day"]) + 7 * DAY for r in rows]
    examples = {t: features(valid, t - 9 * DAY, t) for t in valid}
    if any(examples.get(t) is None for t in targets):
        raise ValueError("Incomplete satellite data")
    probs = probabilities(valid, examples, 2026, sorted(set(targets)))
    for r, t in zip(rows, targets, strict=True):
        prior = {k: v.open for k, v in valid.items() if k <= t - 15 * DAY}
        normal = impact["normal"](prior, t - 7 * DAY, t)
        r.update(probability=probs[t], normal=normal, alarm=bool(probs[t] < normal))


def score(rows):
    slow = sum(r["slow"] for r in rows)
    hits = sum(r["alarm"] and r["slow"] for r in rows)
    false = sum(r["alarm"] and not r["slow"] for r in rows)
    n = len(rows)
    return dict(
        n=n,
        slow=slow,
        detected=hits,
        falseAlarms=false,
        ordinary=n - slow,
        correct=hits + n - slow - false,
        baseline=n - slow,
    )


def main():
    roster = read("web/data/yamal-audit.json")
    evidence = read("data/yamal-duration-2026.json")
    history = read("data/asia-duration.json")
    keys = {r["voyage"] for r in roster}
    if len(roster) != 37 or len(keys) != 37 or evidence.keys() - keys:
        raise ValueError("Roster mismatch")
    rows = [dict(voyage=r["voyage"], **match(r, evidence, history)) for r in roster]
    cases = [r for r in rows if "slow" in r]
    if len({(r["imo"], r["day"]) for r in cases}) != len(cases):
        raise ValueError("Duplicate departure")
    predict(cases)
    report = {
        k: score([r for r in cases if r["status"] == k]) for k in ("confirmed", "provisional")
    }
    print(report, cases)
    (ROOT / "web/data/yamal-duration.json").write_text(
        json.dumps(dict(**report, rows=rows), indent=1, allow_nan=False) + "\n"
    )


if __name__ == "__main__":
    main()

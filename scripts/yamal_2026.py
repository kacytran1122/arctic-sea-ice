"""Replay only reviewed pairs under docs/yamal-2026.md."""

import json
import subprocess
from pathlib import Path

from seaice.bookings import label
from seaice.east_ports import movements

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "web/public"


def audit(state, roster, evidence):
    departures, links = movements(state)
    rows = []
    seen = set()
    for month, group in enumerate(roster, 6):
        prefix = f"2026-{month:02}"
        for name in group["ships"]:
            key = prefix + " " + name
            if key in seen:
                raise ValueError("Duplicate voyage")
            seen.add(key)
            leads = [
                {"imo": t["imo"], "departed": t["departed"]}
                for t in departures
                if t["name"].upper().split() == name.upper().split()
                and t["departed"].startswith(prefix)
            ]
            linked = [c for c in links if dict(imo=c["imo"], departed=c["departed"]) in leads]
            r = evidence.get(key)
            if r and (
                r["origin"] != "Sabetta"
                or not r["day"].startswith(prefix + "-")
                or not r["terminal"]
                or not (len(r["imo"]) == 7 and r["imo"].isdigit())
                or r["name"] != name
                or r["booking"]["terminal"] != r["terminal"]
                or r["arrival"]["terminal"] != r["terminal"]
            ):
                raise ValueError("Unmatched voyage")
            rows.append(
                dict(
                    voyage=key, leads=leads, linked=linked, inSeason=month >= 7, late=label(r or {})
                )
            )
    if evidence.keys() - seen:
        raise ValueError("Unknown voyage")
    return rows


def replay(rows, evidence):
    """Return undefined rates as empty counts, never as zero percent."""
    from datetime import date, timedelta
    from runpy import run_path

    from seaice import paths
    from seaice.daily import read_table
    from seaice.ice_trend import features, probabilities
    from seaice.outlook import observed

    eligible = [r for r in rows if r["late"] is not None and r["inSeason"]]
    if not eligible:
        return None
    normal = run_path(str(ROOT / "scripts/monthly_signal.py"))["normal"]
    day = timedelta(days=1)
    valid = {
        r.day: r
        for r in read_table(paths.DAILY_TABLE)
        if observed(r) and r.final and r.day.year <= 2026
    }
    targets = [date.fromisoformat(evidence[r["voyage"]]["day"]) + 7 * day for r in eligible]
    examples = {t: features(valid, t - 9 * day, t) for t in valid}
    if any(examples.get(t) is None for t in targets):
        raise ValueError("Incomplete ice history")
    prob = probabilities(valid, examples, 2026, sorted(set(targets)))
    for row, t in zip(eligible, targets, strict=True):
        history = {k: v.open for k, v in valid.items() if k <= t - 15 * day}
        row["alarm"] = bool(prob[t] < normal(history, t - 7 * day, t))
    late = sum(r["late"] for r in eligible)
    return dict(
        late=late,
        detected=sum(r["alarm"] for r in eligible if r["late"]),
        onTime=len(eligible) - late,
        falseAlarms=sum(r["alarm"] for r in eligible if not r["late"]),
    )


if __name__ == "__main__":
    state = json.loads(
        subprocess.check_output(
            [
                "git",
                "show",
                "041a37d42d043baaa40f3dd100e2cfdf9fa37972:data/observatory/east-ports.json",
            ],
            cwd=ROOT,
        )
    )
    evidence = json.loads((ROOT / "data/yamal-2026-evidence.json").read_text())
    rows = audit(
        state,
        json.loads((PUBLIC / "yamal-east.json").read_text()),
        evidence,
    )
    if len(rows) != 37:
        raise ValueError("Missing voyages")
    eligible = [r for r in rows if r["late"] is not None and r["inSeason"]]
    print(
        "Roster, in season, trips with leads, linked, paired, eligible:",
        len(rows),
        sum(r["inSeason"] for r in rows),
        sum(bool(r["leads"]) for r in rows),
        sum(bool(r["linked"]) for r in rows),
        sum(r["late"] is not None for r in rows),
        len(eligible),
    )
    print("Booked delays:", replay(rows, evidence) or "Unscored")
    (ROOT / "web/data/yamal-audit.json").write_text(json.dumps(rows, indent=1) + "\n")

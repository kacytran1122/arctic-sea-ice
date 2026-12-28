"""Evidence gate for the separate scheduled arrival comparison."""

import csv
import json
import sys
from collections import Counter
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

from seaice.paths import ROOT

WEB = ROOT / "web/public"
DATA = ROOT / "data"


def read(path):
    return json.loads(path.read_text())


def write(path, rows):
    path.write_text(json.dumps(rows, indent=1, ensure_ascii=False) + "\n")


def extract(source):
    trips = read(DATA / "voyage-conditions.json")
    with source.open() as f:
        rows = [
            r
            for r in csv.DictReader(f)
            if r["from_terminal"] == "Yamal LNG Terminal" and r["voyage"] == "export"
        ]
    result = []
    for t in trips:
        (r,) = [r for r in rows if (r["IMO"], r["start_date"]) == (t["imo"], t["day"])]
        if (
            r["to_country"] != t["country"]
            or (date.fromisoformat(r["end_date"]) - date.fromisoformat(t["day"])).days != t["days"]
        ):
            raise ValueError(t)
        result.append(
            dict(imo=t["imo"], day=t["day"], terminal=r["to_terminal"], end=r["end_date"])
        )
    return result


def utc(s):
    t = datetime.fromisoformat(s)
    if t.utcoffset() != timedelta(0) or "T" not in s:
        raise ValueError("UTC timestamp required")
    return t.astimezone(UTC)


def label(row):
    if not row.get("booking"):
        return None
    b = row["booking"]
    dep = utc(b["departure"])
    if (
        dep.date().isoformat() != row["day"]
        or utc(b["published"]) > dep
        or utc(b["scheduled"]) <= dep
        or not b["source"]
    ):
        raise ValueError("Invalid original berth schedule")
    if not row.get("arrival"):
        return None
    a = row["arrival"]
    if not a["source"] or a["source"] == b["source"] or utc(a["time"]) <= dep:
        raise ValueError("Invalid arrival")
    return utc(a["time"]) - utc(b["scheduled"]) > timedelta(hours=48)


def replay():
    voyages = read(DATA / "sabetta-ports.json")
    reports = read(DATA / "sabetta-evidence.json")
    calls = read(WEB / "voyage-alerts.json")["rows"]
    ice = read(WEB / "ice-impact.json")["duration"]["rows"]
    pairs = []
    seen = set()
    for trip, call, base in zip(voyages, calls, ice, strict=True):
        k = trip["day"], trip["imo"]
        if k in seen or k != (call["day"], call["imo"]) or base["day"] != trip["day"]:
            raise ValueError(k)
        seen.add(k)
        matching = [r for r in reports if all(trip[x] == r[x] for x in ("day", "imo", "terminal"))]
        if matching:
            (record,) = matching
            trip.update(record)
        actual = label(trip)
        if actual is not None:
            pairs.append((trip["day"][:4], actual, base["ice"], call["alert"]))
    if len(reports) != sum("evidence" in x for x in voyages):
        raise ValueError("Unmatched evidence")
    slow = sum(p[1] for p in pairs)
    delta = Counter()
    for year, y, a, b in pairs:
        delta[year] += int(b == y) - int(a == y)
    scores = []
    for i in (2, 3):
        hits = sum(x[1] and x[i] for x in pairs)
        false = sum(not x[1] and x[i] for x in pairs)
        scores.append(dict(detected=hits, recall=hits / slow if slow else None, falseAlarms=false))
    a, b = scores
    passed = (
        (b["recall"] >= max(0.88, a["recall"]) and b["falseAlarms"] < a["falseAlarms"])
        if 0 < slow < len(pairs)
        else None
    )
    return dict(
        total=len(voyages),
        tracks=sum(bool(t.get("track")) for t in voyages),
        escorts=sum(bool(t.get("escort")) for t in voyages),
        bookings=sum(bool(t.get("booking")) for t in voyages),
        matched=len(pairs),
        delayed=slow,
        scores=scores if pairs else None,
        net=delta,
        passed=passed,
        rows=voyages,
    )


if __name__ == "__main__":
    if len(sys.argv) > 1:
        write(DATA / "sabetta-ports.json", extract(Path(sys.argv[1])))
    result = replay()
    print({k: v for k, v in result.items() if k != "rows"})
    write(WEB / "scheduled-delay.json", result)

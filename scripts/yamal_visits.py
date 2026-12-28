"""Compare satellite-derived port visits separately. See docs/yamal-tracks.md."""

import json
from collections import Counter
from datetime import date
from pathlib import Path
from runpy import run_path

ROOT = Path(__file__).resolve().parents[1]
duration = run_path(str(ROOT / "scripts/yamal_duration.py"))
read = duration["read"]
ASIA = {"CHN": "China", "JPN": "Japan", "KOR": "South Korea", "TWN": "Taiwan", "HKG": "Hong Kong"}


def match(start, events, other):
    if len(start) != 1:
        return None
    departure = date.fromisoformat(start[0])
    origins = [
        d
        for d, p, _ in events
        if p == "Sabetta" and 0 <= (departure - date.fromisoformat(d)).days <= 3
    ]
    if len(origins) != 1:
        return None
    ports = sorted(
        (d, p, c) for d, p, c in events if start[0] < d <= "2026-11-30" and p != "Anchorage"
    )
    if not ports:
        return None
    d, p, c = ports[0]
    days = (date.fromisoformat(d) - departure).days
    if (
        c not in ASIA
        or days > 45
        or p.startswith("Chn-")
        or any(start[0] < x <= d for x in other)
        or (len(ports) > 1 and ports[1][0] == d)
    ):
        return None
    return dict(day=start[0], origin=origins[0], port=p, visit=d, country=ASIA[c], days=days)


def build():
    events = read("data/yamal-visits.json")
    data = read("web/data/ais-screen.json")
    ships = {name: imo for imo, name in data["ships"].items()}
    trips = read("web/data/yamal-delivery.json")["unmatched"]
    history = read("data/asia-duration.json")
    leads = {
        r["voyage"]: [(e["imo"], e["departed"][:10]) for e in r["leads"]]
        for r in read("web/data/yamal-audit.json")
    }
    for r in read("web/data/ais-supplement.json"):
        leads.setdefault(r["voyage"], []).append((r["imo"], r["departure"]))
    if len(set(trips)) != 33 or set(events) != set(ships.values()):
        raise ValueError("Unexpected ship roster")
    matches = []
    for key in trips:
        imo = ships[key[8:].upper()]
        if any(i != imo or not d.startswith(key[:7]) for i, d in leads[key]):
            raise ValueError(key)
        others = [d for k, v in leads.items() if k != key for i, d in v if i == imo]
        result = match([d for i, d in leads[key]], events[imo], others)
        if result:
            row = dict(voyage=key, imo=imo, **result)
            row["usual"] = duration["impact"]["comparable"](row, history)
            if row["usual"] is not None:
                row["slow"] = row["days"] > row["usual"] + 2
            matches.append(row)
    cases = [m for m in matches if "slow" in m]
    duration["predict"](cases)
    score = duration["score"](cases)
    return dict(
        ships=len(events),
        visits=sum(map(len, events.values())),
        daily=dict(sorted(Counter(d for v in events.values() for d, _, _ in v).items())),
        first=min(d for v in events.values() for d, _, _ in v),
        matches=matches,
        score=score,
        detection=score["detected"] / score["slow"] if score["slow"] else None,
    )


if __name__ == "__main__":
    (ROOT / "web/data/yamal-visits.json").write_text(
        json.dumps(build(), allow_nan=False, indent=2) + "\n"
    )

"""Screen public NOAA daily observations. Candidate positions never imply arrival."""

import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = "https://noaaocm.blob.core.windows.net/ais/csv2/csv2026/"


def load(path):
    return json.loads((ROOT / path).read_text())


def identity(s):
    return " ".join(s.upper().split())


def roster():
    trips = load("web/data/yamal-delivery.json")["unmatched"]
    names = {identity(v[8:]) for v in trips}
    events = load("data/observatory/east-ports.json")["events"]
    ships = {
        imo: identity(n)
        for imo, rows in events.items()
        for n in rows.values()
        if identity(n) in names
    }
    if set(ships.values()) != names or len(ships) != len(names):
        raise ValueError("Incomplete or ambiguous vessel roster")
    return trips, ships


def screen(lines, ships):
    names = set(ships.values())
    rows = csv.reader(lines)
    header = next(rows)
    if header[:4] != ["mmsi", "base_date_time", "longitude", "latitude"] or header[7:9] != [
        "vessel_name",
        "imo",
    ]:
        raise ValueError("Unsupported AIS fields")
    total = bering = 0
    candidates = set()
    for row in rows:
        total += 1
        if len(row) < 9:
            raise ValueError("Incomplete broadcast")
        lon, lat = float(row[2]), float(row[3])
        if 64 <= lat <= 68 and 165 <= abs(lon) <= 180:
            bering += 1
        imo = row[8].strip().upper().removeprefix("IMO").strip()
        if imo in ships or identity(row[7]) in names:
            candidates.add((row[1], row[0], imo, row[7], lon, lat))
    return dict(messages=total, bering=bering, candidates=sorted(candidates))


if __name__ == "__main__":
    from compression import zstd

    trips, ships = roster()
    reports = []
    for arg in sorted(sys.argv[1:]):
        file = Path(arg)
        with zstd.open(file, "rt", encoding="utf-8-sig", newline="") as f:
            info = screen(f, ships)
        print(file.name, info["messages"], info["bering"], len(info["candidates"]), file=sys.stderr)
        reports.append(dict(day=file.name[4:14], source=INDEX + file.name, **info))
    print(json.dumps(dict(voyages=len(trips), ships=ships, files=reports), indent=2))

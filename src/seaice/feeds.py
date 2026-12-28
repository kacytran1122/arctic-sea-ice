"""Independent public context feeds. Never write the price experiment's inputs."""

import json
from datetime import UTC, datetime
from math import isfinite
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from seaice import paths
from seaice.prices import FRED_URL, parse_fred

ROOT = paths.ROOT / "data" / "observatory"
PORTS = ["Murmansk", "Arkhangelsk", "Sabetta", "Dudinka", "Pevek"]
SERVICE = (
    "https://services9.arcgis.com/weJ1QsnbMYJlCHdG/arcgis/rest/services/"
    "Daily_Ports_Data/FeatureServer/0/query?"
)


def get(url):
    with urlopen(Request(url), timeout=25) as r:
        return r.read().decode()


def half(year, second):
    names = "'port68','port308','port779','port2215','port2457'"
    months = "month > 6" if second else "month <= 6"
    query = urlencode(
        dict(
            where=f"portid in ({names}) AND year={year} AND {months}",
            outFields="date,portname,portcalls",
            f="json",
        )
    )
    response = json.loads(get(SERVICE + query))
    if response.get("exceededTransferLimit"):
        raise ValueError("PortWatch truncated the year")
    days = {}
    for item in response["features"]:
        a = item["attributes"]
        day = a["date"]
        port = a["portname"]
        value = a["portcalls"]
        if not isinstance(value, int) or value < 0:
            continue
        if port in days.setdefault(day, {}):
            raise ValueError("Duplicate port call row")
        days[day][port] = value
    return {day: [row[p] for p in PORTS] for day, row in days.items() if set(row) == set(PORTS)}


def calls(year):
    return half(year, False) | half(year, True)


def refresh(name, load):
    path = ROOT / (name + ".json")
    old = json.loads(path.read_text()) if path.exists() else {}
    try:
        data = load()
        if not data:
            raise ValueError("No complete observations")
    except (OSError, ValueError, KeyError, TypeError) as e:
        print(f"::warning::{name} unavailable, retaining previous data: {e}")
        return
    combined = old | data
    path.write_text(json.dumps(combined, sort_keys=True, indent=1) + "\n")
    print(name, max(combined), len(combined))


def main():
    now = datetime.now(UTC)
    years = [now.year]
    if now.month == 1 or not (ROOT / "calls.json").exists():
        years.insert(0, now.year - 1)
    for year in years:
        refresh("calls", lambda year=year: calls(year))
    for series in ("PCU483111483111", "IGREA", "PNGASEUUSDM", "PNGASJPUSDM"):

        def monthly(series=series):
            values = parse_fred(get(FRED_URL + series), series)
            return {m: v for m, v in values.items() if m >= "2025-01" and isfinite(v)}

        refresh(series, monthly)


if __name__ == "__main__":
    main()

"""Public proxies for the five hypotheses. See docs/gaspulse.md."""

import io
import json
import math
import subprocess
from collections import defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path
from statistics import mean

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
META = json.loads(Path(__file__).with_name("metadata.json").read_text())
HEAT = {tuple(map(int, k.split(","))): v for k, v in META["heat"].items()}
DAY = timedelta(days=1)
KEYS = ("light", "heat", "lng", "wind", "pipe")
GIBS = "https://gibs.earthdata.nasa.gov/wmts/epsg4326/best/VIIRS_NOAA20_"
KYST = "https://kystdatahuset.kystverket.no/ws/api/"
ENTSOG = "https://transparency.entsog.eu/api/v1/operationaldatas"
METEO = "https://previous-runs-api.open-meteo.com/v1/forecast"


def get(url, body=None):
    opts = (
        [] if body is None else ["-H", "Content-Type: application/json", "--data", json.dumps(body)]
    )
    return subprocess.check_output(
        ["curl", "-fsSL", "--compressed", "--max-time", "65", "--retry", "2", url, *opts],
        timeout=205,
    )


def tile_url(key, day):
    if key == "light":
        return GIBS + f"DayNightBand_At_Sensor_Radiance/default/{day}/500m/7/16/81.png"
    return GIBS + f"Brightness_Temp_BandI5_Night/default/{day}/250m/8/35/167.png"


def contrast(key, body):
    light = key == "light"
    west, north, width, x, y, dx, dy = (
        (2.25, 54, 2.25, 4.21, 51.99, 0.03, 0.02)
        if light
        else (7.875, 50.625, 1.125, 8.435, 49.515, 0.018, 0.012)
    )
    with Image.open(io.BytesIO(body)) as im:
        if im.size != (512, 512):
            raise ValueError("Bad VIIRS tile")
        scale = 512 / width

        def box(lon):
            x0, x1 = [round((lon + t - west) * scale) for t in (-dx, dx)]
            y0, y1 = [round((north - y + t) * scale) for t in (-dy, dy)]
            patch = im.crop((x0, y0, x1, y1)).convert("RGBA")
            values = []
            for r, g, b, a in patch.get_flattened_data():
                if a and (light or (r, g, b) in HEAT):
                    values.append(r if light else HEAT[r, g, b])
            if len(values) * 2 >= patch.width * patch.height:
                return mean(values)

        a, b = box(x), box(x + (0.12 if light else -0.12))
        if a is not None and b is not None:
            return round(a - b, 5)


def wind(doc):
    h = doc["hourly"]
    if doc["utc_offset_seconds"] != 0:
        raise ValueError("Expected UTC")
    days = defaultdict(list)
    for t, a, b in zip(
        h["time"],
        h["wind_speed_100m_previous_day2"],
        h["wind_speed_100m_previous_day3"],
        strict=True,
    ):
        if a is not None and b is not None:
            days[str(date.fromisoformat(t[:10]) - DAY)].append(a - b)
    return {k: round(mean(v), 6) for k, v in days.items() if len(v) >= 18}


def flows(doc):
    rows = {}
    for r in doc["operationaldatas"]:
        if (r["operatorKey"], r["pointKey"], r["directionKey"], r["unit"], r["indicator"]) != (
            "DE-TSO-0005",
            "ITP-00188",
            "entry",
            "kWh/d",
            "Physical Flow",
        ):
            raise ValueError("Wrong pipeline")
        if r["value"] is None:
            continue
        d = r["periodFrom"][:10]
        rows[d] = [r["value"], max(r["periodTo"][:10], r["lastUpdateDateTime"][:10])]
    return rows


def pipeline(rows, d):
    for lag in range(2, 66):
        window = [rows.get(str(d - (lag + i) * DAY)) for i in range(14)]
        if all(r and r[1] < str(d) for r in window):
            return round((sum(r[0] for r in window[:7]) - sum(r[0] for r in window[7:])) / 7e6, 6)
    return None


def inside(x, y, ring):
    return (
        sum(
            (b > y) != (d > y) and x < a + (c - a) * (y - b) / (d - b)
            for (a, b), (c, d) in zip(ring[:-1], ring[1:], strict=True)
        )
        % 2
        == 1
    )


def ships(positions, cache=None):
    activity = defaultdict(set)
    times = defaultdict(list)
    for m, t, x, y, _, sog, *_rest in positions:
        activity[t[:10]].add(m)
        if sog is not None and 0 <= sog <= 1 and any(inside(x, y, p) for p in META["areas"]):
            times[t[:10], m].append(t)
    waiting = {
        (d, m)
        for (d, m), v in times.items()
        if datetime.fromisoformat(max(v)) - datetime.fromisoformat(min(v)) >= timedelta(minutes=30)
    }
    counts = {}
    for year in sorted({d[:4] for d in activity}):
        ids = sorted({m for d, m in waiting if d.startswith(year)})
        kinds = {}
        if ids:
            file = cache / f"registry-{year}-{len(ids)}" if cache else None
            if file and file.exists():
                data = json.loads(file.read_text())
            else:
                data = json.loads(
                    get(
                        KYST + "ais_shipreg/statinfo/for-mmsis-time",
                        dict(mmsiIds=ids, start=int(year), end=int(year)),
                    )
                )
                if file and data["success"]:
                    file.write_text(json.dumps(data))
            if not data["success"] or not data["data"]:
                raise ValueError("No ship register")
            kinds = {r["mmsi"]: r["shiptypelevel5"] for r in data["data"]}
        for d, ids_seen in activity.items():
            if not d.startswith(year):
                continue
            vessels = {m for t, m in waiting if d == t and kinds.get(m) == "LNG Tanker"}
            if ids_seen - vessels:
                counts[d] = len(vessels)
    return counts


def average(obs, day, n):
    v = [obs.get(str(day - i * DAY)) for i in range(3, 10)]
    good = [x for x in v if x is not None and math.isfinite(x)]
    if len(good) >= n:
        return round(mean(good), 6)


def build(raw, days):
    out = {k: {} for k in KEYS}
    for d in days:
        for k in KEYS:
            if k == "pipe":
                v = pipeline(raw[k], d)
            elif k == "wind":
                v = raw[k].get(str(d))
            else:
                v = average(raw[k], d, 5 if k == "lng" else 3)
            if v is not None:
                out[k][str(d)] = v
    return out


def remote(k, d):
    if k == "wind":
        url = (
            f"{METEO}?latitude=54&longitude=8&hourly=wind_speed_100m_previous_day2,"
            f"wind_speed_100m_previous_day3&start_date={d + DAY}&end_date={d + DAY}"
            "&models=gfs_global"
        )
        return wind(json.loads(get(url)))
    if k == "pipe":
        url = (
            f"{ENTSOG}?pointDirection=DE-TSO-0005ITP-00188entry&indicator=Physical%20Flow"
            f"&periodType=day&from={d - 80 * DAY}&to={d}&limit=500"
        )
        return flows(json.loads(get(url)))
    if k == "lng":
        body = dict(
            bbox="23.25,70.64,23.45,70.72",
            start=(d - 9 * DAY).strftime("%Y%m%d0000"),
            end=(d - 2 * DAY).strftime("%Y%m%d0000"),
            minSpeed=-1,
        )
        reply = json.loads(get(KYST + "ais/positions/within-bbox-time", body))
        if not reply["success"]:
            raise ValueError(reply["msg"])
        return ships(reply["data"])
    return {str(d - i * DAY): contrast(k, get(tile_url(k, d - i * DAY))) for i in range(3, 10)}


def archive(cache):
    raw = {k: {} for k in KEYS}
    for letter, key in (("g", "light"), ("f", "heat")):
        for p in cache.glob(letter + "????-??-??.png"):
            raw[key][p.stem[1:]] = contrast(key, p.read_bytes())
    for year in range(2024, 2027):
        raw["pipe"].update(flows(json.loads((cache / f"p{year}").read_text())))
    raw["wind"] = wind(json.loads((cache / "w23").read_text()))
    positions = (r for path in cache.glob("b????-??-??") for r in json.loads(path.read_text()))
    raw["lng"] = ships(positions, cache)
    return raw

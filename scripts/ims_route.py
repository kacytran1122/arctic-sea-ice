"""Build the operational ice ledger from US NIC IMS G02156 daily ASCII charts."""

import gzip
import hashlib
import json
import re
from datetime import date, datetime, timedelta
from pathlib import Path
from urllib.request import urlopen

import numpy as np
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[1]
BASE = "https://noaadata.apps.nsidc.org/NOAA/G02156/"
TRACK = [
    (71.3, 72.1),
    (73, 73),
    (74.5, 77),
    (76.8, 95),
    (77.9, 104),
    (77.5, 110),
    (75, 125),
    (74.4, 138),
    (74.5, 142),
    (73.5, 152),
    (71, 170),
    (69.6, 179),
    (68.5, 185),
    (66, 191),
]
SIZE = 6144


def read(path, url):
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with urlopen(url, timeout=180) as resp:
            body = resp.read()
        path.write_bytes(body)
    return path.read_bytes()


def xyz(lat, lon):
    a, b = np.deg2rad(lat), np.deg2rad(lon)
    return 6371 * np.column_stack((np.cos(a) * np.cos(b), np.cos(a) * np.sin(b), np.sin(a)))


def corridor(cache):
    def coords(name):
        raw = read(cache / f"{name}.gz", BASE + f"metadata/ims{name}_4km.bin.gz")
        return np.frombuffer(gzip.decompress(raw), "<f4").reshape(SIZE, SIZE)

    lat, lon = coords("lat"), coords("lon")
    track = np.vstack([np.linspace(a, b, 1001) for a, b in zip(TRACK[:-1], TRACK[1:], strict=True)])
    tree = cKDTree(xyz(*track.T))
    r, c = np.where((lat > 65) & (lat < 79) & (lon > 70) & (lon < 193))
    dist = tree.query(xyz(lat[r, c], lon[r, c]), distance_upper_bound=35)[0]
    # IMS ASCII begins at lower left. NSIDC geolocation binaries begin at upper left.
    return np.ravel_multi_index((SIZE - 1 - r[dist <= 35], c[dist <= 35]), lat.shape)


def sample(cache, day, index):
    directory = BASE + f"4km/{day.year}/"
    listing = read(cache / f"{day.year}.html", directory).decode()
    file = re.search(rf"ims{day:%Y%j}_00UTC_4km_v1\.\d\.asc\.gz", listing)
    if not file:
        raise ValueError(day)
    url = directory + file[0]
    body = read(cache / f"{day}.gz", url)
    lines = gzip.decompress(body).splitlines()
    processed = datetime.strptime(
        lines[1].decode().split(": ", 1)[1].strip(), "%a %b %d %H:%M:%S %Y"
    ).date()
    if abs((processed - day).days) > 2 or not all(len(row) == SIZE for row in lines[-SIZE:]):
        raise ValueError(day)
    cells = np.frombuffer(b"".join(lines[-SIZE:]), "u1")[index] - 48
    ice = int(np.sum(cells == 3))
    sea = int(np.sum(cells == 1)) + ice
    return dict(
        date=str(max(processed, day) + timedelta(days=7)),
        processed=str(processed),
        ice=ice,
        marine=sea,
        value=ice / sea,
        source=url,
        sha256=hashlib.sha256(body).hexdigest(),
    )


if __name__ == "__main__":
    import sys

    cache = Path(sys.argv[1])
    index = corridor(cache)
    print("Route cells", len(index), flush=True)
    rows = {}
    for y in range(2011, 2027):
        for m in range(1, 13):
            day = date(y, m, 15)
            rows[str(day)[:7]] = sample(cache, day, index)
    (ROOT / "data/ims-route.json").write_text(json.dumps(rows, indent=1) + "\n")

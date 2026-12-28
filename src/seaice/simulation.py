"""Least-time four-neighbour paths using offline PolarRoute speed curves."""

import json
import re

import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra

from seaice import arrivals, east_ports, paths, taiwan


def route(speed, west, east):
    ids = np.arange(speed.size).reshape(speed.shape)
    a = np.r_[ids[:-1].ravel(), ids[:, :-1].ravel()]
    b = np.r_[ids[1:].ravel(), ids[:, 1:].ravel()]
    v = speed.ravel()
    ok = (v[a] > 0) & (v[b] > 0)
    a, b = a[ok], b[ok]
    cost = 12.5 / v[a] + 12.5 / v[b]
    graph = csr_matrix((cost, (a, b)), shape=(v.size, v.size))
    times, prev, _ = dijkstra(
        graph, directed=False, indices=west, min_only=True, return_predecessors=True
    )
    node = east[np.argmin(times[east])]
    if not np.isfinite(times[node]):
        return None
    days = times[node] / 24
    line = []
    while node >= 0:
        line.append(divmod(int(node), speed.shape[1]))
        node = prev[node]
    return dict(days=round(days, 2), path=line[::-1])


def build(maps):
    spec = json.loads((paths.ROOT / "data/simulation.json").read_text())
    water = np.zeros(maps["rows"] * maps["columns"], bool)
    water[spec["water"]] = True
    results = {}
    for ice in [*maps["years"].values(), maps["latest"]]:
        if not ice:
            continue
        runs = re.findall(r"([a-f])(\d+)", ice["cells"])
        bins = np.repeat([ord(c) - 97 for c, _ in runs], [int(n) for _, n in runs])
        bins[~water] = 5
        results[ice["day"]] = {
            key: route(np.array(values)[bins].reshape(maps["rows"], -1), spec["west"], spec["east"])
            for key, values in spec["speeds"].items()
        }
    return dict(routes=results, capacity=spec["capacity"], backup=spec["backup"])


def publish():
    result = build(json.loads(paths.MAPS.read_text()))
    result["arrivals"] = arrivals.public()
    result["arrivals"]["watch"] = east_ports.public()
    result["arrivals"]["taiwan"] = taiwan.public()
    result["arrivals"]["east"] = json.loads(
        (paths.SITE_DATA.parent / "yamal-east.json").read_text()
    )
    result["live"] = json.loads((paths.ROOT / "data/observatory/gas-live.json").read_text())
    paths.SITE_DATA.mkdir(exist_ok=True, parents=True)
    (paths.SITE_DATA / "lab.json").write_text(
        json.dumps(result, separators=(",", ":"), allow_nan=False)
    )

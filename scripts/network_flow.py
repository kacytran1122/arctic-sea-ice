"""Run in the offline PyPSA-Eur environment. See docs/network-test.md."""

import ast
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pypsa
from scipy.spatial import cKDTree
from scripts.build_gas_input_locations import build_gem_lng_data
from scripts.build_gas_network import load_dataset, prepare_dataset

ROOT = Path(__file__).resolve().parents[1]


def table(key):
    return pd.read_csv(f"data/IGGIELGN_{key}.csv", sep=";")


raw = load_dataset("data/IGGIELGN_PipeSegments.geojson")
pipe = prepare_dataset(raw.copy())
csv = table("PipeSegments")
assert list(raw.id) == list(csv.id) and len(pipe) == 6323
ends = np.asarray(csv.node_id.map(ast.literal_eval).tolist())
coords = {}
for (a, b), line in zip(ends, pipe.geometry, strict=True):
    coords.setdefault(a, line.coords[0][:2])
    coords.setdefault(b, line.coords[-1][:2])
ids = np.asarray(list(coords))
xy = np.asarray(list(coords.values()))


def xyz(points):
    lon, lat = np.radians(points).T
    return np.c_[np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.sin(lat)]


tree = cKDTree(xyz(xy))


def snap(points):
    return ids[tree.query(xyz(points))[1]]


lng = build_gem_lng_data("gem.xlsx").query("Status=='Operating'")
supply = (
    pd.Series(
        lng.CapacityInMtpa.to_numpy(float) * 1649.224 * 0.1,
        index=snap(lng[["Longitude", "Latitude"]].to_numpy(float)),
    )
    .groupby(level=0)
    .sum()
)
consumers = table("Consumers").query("country_code=='DE'")
load = pd.Series(snap(consumers[["long", "lat"]].to_numpy(float))).value_counts(normalize=True)
n = pypsa.Network()
n.set_snapshots(range(13))
n.add("Carrier", "gas")
n.add("Bus", ids, carrier="gas", x=xy[:, 0], y=xy[:, 1])
n.add(
    "Link",
    [f"pipe{i}" for i in range(len(pipe))],
    bus0=ends[:, 0],
    bus1=ends[:, 1],
    carrier="gas",
    p_nom=0.1 * pipe.p_nom.to_numpy(),
    p_min_pu=-pipe.bidirectional.to_numpy(float),
)
n.add(
    "Generator",
    "terminal-" + supply.index,
    bus=supply.index.to_numpy(),
    carrier="gas",
    p_nom=supply.to_numpy(),
    marginal_cost=1.0,
)
n.add(
    "Load",
    load.index,
    bus=load.index.to_numpy(),
    carrier="gas",
    p_set=np.outer(np.arange(13) * 1e6 / 720, load.to_numpy()),
)
n.add(
    "Generator",
    "backup-" + load.index,
    bus=load.index.to_numpy(),
    carrier="gas",
    p_nom=20000,
    marginal_cost=1.3,
)
print(n, flush=True)
assert n.optimize(solver_name="highs", threads=2, include_objective_constant=False)[1] == "optimal"
dispatch = n.generators_t.p
backup = dispatch.filter(regex="^backup-").sum(axis=1).to_numpy() * 720 / 1e6
assert np.allclose(dispatch.sum(axis=1) * 720 / 1e6, np.arange(13))
assert np.all(np.diff(backup) >= -1e-6)
# Retain normalised flow intensities for all 13 levels, geometry in hundredths of a degree.
flows = np.abs(n.links_t.p0.to_numpy())
geom = [
    np.rint(np.array(line.coords)[:, :2] * 100).astype(int).ravel().tolist()
    for line in pipe.geometry
]
out = dict(
    nodes=len(ids),
    pipes=len(pipe),
    loops=int(sum(ends[:, 0] == ends[:, 1])),
    terminals=len(lng),
    sites=len(consumers),
    backup=backup.round(7).tolist(),
)
print(out)
(ROOT / "data/network-supply.json").write_text(json.dumps(out, indent=1) + "\n")
drawing = dict(
    lines=geom,
    flow=[[[int(i), round(float(row[i]))] for i in np.flatnonzero(row > 0.5)] for row in flows],
    lng=np.round(lng[["Longitude", "Latitude"]].to_numpy(float), 3).tolist(),
)
(ROOT / "web/public/pipes.json").write_text(
    json.dumps(drawing, separators=(",", ":"), allow_nan=False)
)

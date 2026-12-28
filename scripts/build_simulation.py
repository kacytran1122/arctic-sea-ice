"""Offline only. Run from the input directory with PyPSA-Eur on PYTHONPATH."""

import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pypsa
from polar_route.vessel_performance.vessels.SDA import SDA
from scripts.build_gas_input_locations import build_gem_lng_data

from seaice.grid import load_grid

ship = SDA(json.loads(Path("polar/examples/vessel_config/SDA.config.json").read_text()))


def speed(sic):
    if sic > 80:
        return 0
    cell = SimpleNamespace(id=0, agg_data=dict(SIC=sic, speed=26.5, thickness=1.0, density=900))
    return round(float(ship.model_speed(cell).agg_data["speed"][0]), 5)


speeds = {
    offset: [speed(max(0, x + offset)) for x in [7.5, 27.5, 55, 80, 95]] + [0]
    for offset in [-20, 0, 20]
}
terminals = build_gem_lng_data("gem.xlsx").query("Status=='Operating' and Country=='Germany'")
capacity = float(terminals.CapacityInMtpa.astype(float).sum()) * 1649.224
print(capacity, speeds, flush=True)
assert capacity > 0
# Independent 30-day delivery scenarios. Normalise price to one.
cases = [(spare, count) for spare in [0, 5, 10, 20, 40] for count in range(13)]
n = pypsa.Network()
n.set_snapshots(range(len(cases)))
n.add("Carrier", "gas")
n.add("Bus", "DE", carrier="gas")
n.add(
    "Load",
    "missing",
    bus="DE",
    carrier="gas",
    p_set=np.array([count * 1e6 / 720 for _, count in cases]),
)
n.add(
    "Generator",
    "LNG",
    bus="DE",
    carrier="gas",
    p_nom=capacity,
    p_max_pu=np.array([s / 100 for s, _ in cases]),
    marginal_cost=1.0,
)
n.add("Generator", "backup", bus="DE", carrier="gas", p_nom=20000, marginal_cost=1.3)
assert n.optimize(solver_name="highs", threads=1, include_objective_constant=False)[1] == "optimal"
backup = (n.generators_t.p.backup * 720 / 1e6).round(6).to_numpy().reshape(-1, 13).tolist()
grid = load_grid(Path("grid.nc"))
out = dict(
    capacity=capacity,
    speeds=speeds,
    backup=backup,
    west=np.flatnonzero(grid.west_gate).tolist(),
    east=np.flatnonzero(grid.east_gate).tolist(),
    water=np.flatnonzero(grid.navigable).tolist(),
)
(Path(__file__).resolve().parents[1] / "data/simulation.json").write_text(
    json.dumps(out, separators=(",", ":"))
)

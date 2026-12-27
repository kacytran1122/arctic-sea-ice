"""Prints the extra figures quoted in docs/results.md.

Run: uv run python scripts/results_check.py
The part about other rules needs the yearly ice files, so run `uv run seaice build` first.
"""

from concurrent.futures import ProcessPoolExecutor
from datetime import date

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra

from seaice import paths
from seaice.contract import STRIKE_DAYS
from seaice.daily import MISSING_CODE, read_ice_file, read_table
from seaice.evaluate import (
    REDRAWS,
    SECOND_LOOK_YEARS,
    SEED,
    TEST_YEARS,
    measure_skill,
    past_forecasts,
)
from seaice.forecast import ISSUE_DATES, ice_inputs
from seaice.grid import load_grid
from seaice.season import SEASON_END, SEASON_START, all_seasons

BLOCK_YEARS = 4
WORKERS = 4
COAST_COST = 3.0  # keeps the lane off the shore where it can
LANE_RULES = {
    "80% of the lane under 15% ice": lambda lane: (lane < 15).mean(axis=1) >= 0.8,
    "80% of the lane under 50% ice": lambda lane: (lane < 50).mean(axis=1) >= 0.8,
    "average ice along the lane under 20%": lambda lane: lane.mean(axis=1) < 20,
}


def block_range(gains: np.ndarray) -> tuple[float, float]:
    """90% range of the average gain when runs of four neighbouring years move together."""
    rng = np.random.default_rng(SEED)
    starts = rng.integers(0, len(gains), size=(REDRAWS, len(gains) // BLOCK_YEARS))
    picks = (starts[..., None] + np.arange(BLOCK_YEARS)) % len(gains)
    means = gains[picks].reshape(REDRAWS, -1).mean(axis=1)
    return tuple(np.percentile(means, [5, 95]))


def forecast_checks() -> None:
    rows = read_table(paths.DAILY_TABLE)
    open_days = {s.year: float(s.open_days) for s in all_seasons(rows)}
    for issue in ISSUE_DATES:
        inputs = ice_inputs(rows, issue)
        second = measure_skill(past_forecasts(inputs, open_days, SECOND_LOOK_YEARS))
        past = past_forecasts(inputs, open_days, TEST_YEARS)
        gains = np.array([abs(p.trend - p.actual) - abs(p.ridge - p.actual) for p in past])
        low, high = block_range(gains)
        print(
            f"{issue.name}: 1999 to 2026 trend {second.trend_miss:.1f}, ridge "
            f"{second.ridge_miss:.1f}, gain {second.gain:.1f} "
            f"({second.gain_low:.1f} to {second.gain_high:.1f}); "
            f"blocks of {BLOCK_YEARS} years {low:.1f} to {high:.1f}"
        )


def fixed_lane() -> tuple[np.ndarray, np.ndarray]:
    """The shortest course through the route that keeps away from the coast."""
    grid = load_grid(paths.GRID)
    rows, cols = grid.navigable.shape
    padded = np.pad(grid.ocean, 1, constant_values=True)
    near_land = ~(padded[:-2, 1:-1] & padded[2:, 1:-1] & padded[1:-1, :-2] & padded[1:-1, 2:])
    cost = np.where(near_land, COAST_COST, 1.0)
    index = np.arange(rows * cols).reshape(rows, cols)
    links = []
    for a, b in (
        (np.s_[:, :-1], np.s_[:, 1:]),
        (np.s_[:-1, :], np.s_[1:, :]),
    ):
        both = grid.navigable[a] & grid.navigable[b]
        links.append((index[a][both], index[b][both], ((cost[a] + cost[b]) / 2)[both]))
    start, end, weight = (np.concatenate(part) for part in zip(*links, strict=True))
    graph = coo_matrix((weight, (start, end)), shape=(rows * cols, rows * cols)).tocsr()
    west = index[grid.west_gate]
    distance, before, _ = dijkstra(
        graph, directed=False, indices=west, return_predecessors=True, min_only=True
    )
    east = index[grid.east_gate]
    cell, lane = int(east[distance[east].argmin()]), []
    while cell >= 0:
        lane.append(cell)
        cell = int(before[cell])
    return np.unravel_index(lane, (rows, cols))


def open_days_by_rule(year: int) -> dict[str, int]:
    file = next(p for p in sorted(paths.YEARLY.glob(f"sic_psn25_{year}0101-*.nc"), reverse=True))
    days, ice = read_ice_file(file)
    start, end = date(year, *SEASON_START), date(year, *SEASON_END)
    wanted = [i for i, d in enumerate(days) if start <= d <= end]
    lane_rows, lane_cols = fixed_lane()
    lane = ice[wanted][:, lane_rows, lane_cols].astype(float)
    lane = lane[(lane != MISSING_CODE).all(axis=1)]
    return {name: int(rule(lane).sum()) for name, rule in LANE_RULES.items()}


def other_rules() -> None:
    with ProcessPoolExecutor(WORKERS) as pool:
        counts = list(pool.map(open_days_by_rule, TEST_YEARS))
    for name in LANE_RULES:
        shortfall = np.mean([max(STRIKE_DAYS - c[name], 0) for c in counts])
        print(f"{name}: average shortfall {shortfall:.1f} days")


if __name__ == "__main__":
    forecast_checks()
    if any(paths.YEARLY.glob("*.nc")):
        other_rules()
    else:
        print("no yearly ice files here, so the other rules were skipped")

"""Is there a way through? Finds ice-free paths from the Kara Sea to the Bering Strait."""

from collections import deque

import numpy as np

OPEN_WATER_LIMIT = 15  # percent ice; below this a cell counts as open water
SMOOTHING_DAYS = 5
_STEPS = ((0, 1), (1, 0), (0, -1), (-1, 0))  # cells must share a side, so 25 km wide at least


def find_path(
    passable: np.ndarray, start: np.ndarray, goal: np.ndarray
) -> list[tuple[int, int]] | None:
    """Shortest path through passable cells from any start cell to any goal cell, or None."""
    rows, cols = passable.shape
    came_from: dict[tuple[int, int], tuple[int, int] | None] = {
        (int(r), int(c)): None for r, c in np.argwhere(start & passable)
    }
    queue = deque(came_from)
    while queue:
        cell = queue.popleft()
        if goal[cell]:
            return _walk_back(came_from, cell)
        for dr, dc in _STEPS:
            nxt = (cell[0] + dr, cell[1] + dc)
            inside = 0 <= nxt[0] < rows and 0 <= nxt[1] < cols
            if inside and passable[nxt] and nxt not in came_from:
                came_from[nxt] = cell
                queue.append(nxt)
    return None


def _walk_back(came_from: dict, cell: tuple[int, int]) -> list[tuple[int, int]]:
    path = []
    while cell is not None:
        path.append(cell)
        cell = came_from[cell]
    return path[::-1]


def is_open(ice_percent: np.ndarray, navigable, west_gate, east_gate) -> bool:
    """True when open water links the two ends of the route. Missing cells count as closed."""
    passable = navigable & (ice_percent < OPEN_WATER_LIMIT)
    return find_path(passable, west_gate, east_gate) is not None


def smooth(open_days: np.ndarray) -> np.ndarray:
    """Majority vote over 5 days, so one stormy or noisy day does not end a season."""
    half = SMOOTHING_DAYS // 2
    flags = np.asarray(open_days, dtype=bool)
    return np.array(
        [flags[max(0, i - half) : i + half + 1].mean() > 0.5 for i in range(len(flags))], dtype=bool
    )

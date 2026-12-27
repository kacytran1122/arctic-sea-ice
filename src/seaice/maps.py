"""Small ice maps for the web page: one per year on September 15, plus the latest day."""

import base64
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import numpy as np

from seaice.daily import MISSING_CODE, read_ice_file
from seaice.grid import Grid
from seaice.route import OPEN_WATER_LIMIT, find_path

MAP_DAY = (9, 15)  # close to the yearly minimum, so it shows the best chance of a way through
# Upper edges of the ice classes, percent. Class 0 is open water, matching the open-day rule.
CLASS_EDGES = (OPEN_WATER_LIMIT, 40, 70, 90)
LAND_CLASS = 9


@dataclass(frozen=True)
class IceMap:
    day: date
    cells: str  # one digit per grid cell, row by row, base64 of raw bytes
    path: list[tuple[int, int]] | None  # row, column of each step of an ice-free path


def classify(ice: np.ndarray, ocean: np.ndarray) -> np.ndarray:
    classes = np.digitize(ice, CLASS_EDGES).astype(np.uint8)
    return np.where(ocean & (ice != MISSING_CODE), classes, LAND_CLASS).astype(np.uint8)


def make_map(day: date, ice: np.ndarray, grid: Grid) -> IceMap:
    passable = grid.navigable & (ice < OPEN_WATER_LIMIT)
    path = find_path(passable, grid.west_gate, grid.east_gate)
    packed = base64.b64encode(classify(ice, grid.ocean).tobytes()).decode("ascii")
    return IceMap(day=day, cells=packed, path=path)


def map_for_year(path: Path, year: int, grid: Grid) -> IceMap:
    days, ice = read_ice_file(path)
    day = date(year, *MAP_DAY)
    return make_map(day, ice[days.index(day)], grid)

"""Small ice maps for the web page: one per year on September 15, plus the latest day."""

from dataclasses import dataclass
from datetime import date
from itertools import groupby
from pathlib import Path

import numpy as np

from seaice.daily import MISSING_CODE, read_ice_file
from seaice.grid import Grid
from seaice.route import OPEN_WATER_LIMIT, find_path

MAP_DAY = (9, 15)  # close to the yearly minimum, so it shows the best chance of a way through
# Upper edges of the ice classes, percent. Class 0 is open water, matching the open-day rule.
CLASS_EDGES = (OPEN_WATER_LIMIT, 40, 70, 90)
LAND_CLASS = 5
CLASS_LETTERS = "abcdef"  # f is land or no data


@dataclass(frozen=True)
class IceMap:
    day: date
    cells: str  # run lengths, row by row: "a12e3" is 12 cells of class 0, then 3 of class 4
    path: list[tuple[int, int]] | None  # row, column of each step of an ice-free path


def classify(ice: np.ndarray, ocean: np.ndarray) -> np.ndarray:
    classes = np.digitize(ice, CLASS_EDGES).astype(np.uint8)
    return np.where(ocean & (ice != MISSING_CODE), classes, LAND_CLASS).astype(np.uint8)


def make_map(day: date, ice: np.ndarray, grid: Grid) -> IceMap:
    passable = grid.navigable & (ice < OPEN_WATER_LIMIT)
    path = find_path(passable, grid.west_gate, grid.east_gate)
    return IceMap(day=day, cells=run_lengths(classify(ice, grid.ocean)), path=path)


def run_lengths(classes: np.ndarray) -> str:
    runs = ((c, sum(1 for _ in group)) for c, group in groupby(classes.ravel().tolist()))
    return "".join(f"{CLASS_LETTERS[c]}{n}" for c, n in runs)


def map_from_file(path: Path, day: date, grid: Grid) -> IceMap:
    days, ice = read_ice_file(path)
    return make_map(day, ice[days.index(day)], grid)

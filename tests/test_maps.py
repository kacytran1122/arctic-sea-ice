from datetime import date

import numpy as np

from seaice.grid import Grid
from seaice.maps import LAND_CLASS, classify, make_map, run_lengths


def small_grid() -> Grid:
    """One row of water from the Kara Sea to the Bering Strait."""
    return Grid(
        latitude=np.array([[75.0, 74.0, 66.0]]),
        longitude=np.array([[69.0, 140.0, 190.0]]),
        ocean=np.array([[True, True, True]]),
        x_km=np.array([0.0, 25.0, 50.0]),
        y_km=np.array([0.0]),
    )


def test_classes_split_at_the_open_water_limit():
    ice = np.array([[0, 14, 15, 39, 40, 95]], dtype=np.uint8)
    assert classify(ice, np.ones((1, 6), dtype=bool)).tolist() == [[0, 0, 1, 1, 2, 4]]


def test_land_and_missing_cells_share_a_class():
    ice = np.array([[0, 255]], dtype=np.uint8)
    assert (classify(ice, np.array([[False, True]])) == LAND_CLASS).all()


def test_map_carries_the_path_when_the_route_is_open():
    ice = np.zeros((1, 3), dtype=np.uint8)
    result = make_map(date(2020, 9, 15), ice, small_grid())
    assert result.path == [(0, 0), (0, 1), (0, 2)]
    assert result.cells == "a3"


def test_map_has_no_path_when_ice_blocks_the_middle():
    ice = np.array([[0, 80, 0]], dtype=np.uint8)
    assert make_map(date(1990, 9, 15), ice, small_grid()).path is None


def test_run_lengths_join_equal_neighbours_across_rows():
    assert run_lengths(np.array([[0, 0, 4], [4, 5, 5]], dtype=np.uint8)) == "a2e2f2"

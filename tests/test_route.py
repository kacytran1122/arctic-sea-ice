import numpy as np

from seaice.route import find_path, is_open, smooth

WATER = np.ones((3, 5), dtype=bool)
WEST = np.zeros((3, 5), dtype=bool)
WEST[:, 0] = True
EAST = np.zeros((3, 5), dtype=bool)
EAST[:, 4] = True


def test_open_when_every_cell_is_clear():
    assert is_open(np.zeros((3, 5)), WATER, WEST, EAST)


def test_closed_when_a_wall_of_ice_crosses_the_route():
    ice = np.zeros((3, 5))
    ice[:, 2] = 80
    assert not is_open(ice, WATER, WEST, EAST)


def test_fifteen_percent_counts_as_ice():
    ice = np.zeros((3, 5))
    ice[:, 2] = 15
    assert not is_open(ice, WATER, WEST, EAST)
    ice[:, 2] = 14
    assert is_open(ice, WATER, WEST, EAST)


def test_missing_cells_count_as_closed():
    ice = np.zeros((3, 5))
    ice[:, 2] = 255
    assert not is_open(ice, WATER, WEST, EAST)


def test_cells_touching_only_at_a_corner_do_not_connect():
    passable = np.array([[True, False], [False, True]])
    start = np.array([[True, False], [False, False]])
    goal = np.array([[False, False], [False, True]])
    assert find_path(passable, start, goal) is None


def test_path_goes_round_the_ice():
    ice = np.zeros((3, 5))
    ice[:2, 2] = 90
    path = find_path(WATER & (ice < 15), WEST, EAST)
    assert (2, 2) in path
    assert path[0][1] == 0 and path[-1][1] == 4


def test_land_blocks_the_route():
    navigable = WATER.copy()
    navigable[:, 3] = False
    assert not is_open(np.zeros((3, 5)), navigable, WEST, EAST)


def test_one_closed_day_inside_an_open_spell_is_smoothed_away():
    assert smooth(np.array([1, 1, 1, 0, 1, 1, 1], dtype=bool)).all()


def test_one_open_day_alone_is_not_a_season():
    assert not smooth(np.array([0, 0, 0, 1, 0, 0, 0], dtype=bool)).any()

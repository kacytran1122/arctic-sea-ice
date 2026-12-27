import numpy as np

from seaice.grid import Grid


def grid_at(latitude: float, longitude: float) -> Grid:
    return Grid(
        latitude=np.array([[latitude]]),
        longitude=np.array([[longitude]]),
        ocean=np.array([[True]]),
        x_km=np.array([0.0]),
        y_km=np.array([0.0]),
    )


def test_open_sea_north_of_78_is_not_part_of_the_route():
    assert not grid_at(78.1, 150.0).navigable.any()


def test_the_whole_width_of_vilkitsky_strait_counts():
    assert grid_at(78.1, 104.2).navigable.all()


def test_shokalsky_strait_further_north_does_not_count():
    assert not grid_at(79.1, 103.8).navigable.any()


def test_land_is_never_navigable():
    grid = grid_at(75.0, 150.0)
    land = Grid(grid.latitude, grid.longitude, np.array([[False]]), grid.x_km, grid.y_km)
    assert not land.navigable.any()


def test_seas_do_not_overlap():
    grid = grid_at(75.0, 140.0)
    assert [bool(grid.sea(n).any()) for n in ("kara", "laptev", "east_siberian", "chukchi")] == [
        False,
        False,
        True,
        False,
    ]

"""The 25 km satellite grid, cut down to the Russian Arctic."""

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import xarray as xr

# Rows and columns of the full 448 x 304 grid that cover the Northern Sea Route.
WINDOW_ROWS = slice(120, 262)
WINDOW_COLUMNS = slice(55, 262)

OCEAN = 50  # code for ocean in the grid file's surface_type
NORTH_LIMIT = 78.0  # keeps the path off the open-ocean way round Severnaya Zemlya
# Vilkitsky Strait, the one way past Cape Chelyuskin, straddles 78N. Without this box the
# limit above would cut the strait to half its real width.
STRAIT_WEST, STRAIT_EAST, STRAIT_NORTH_LIMIT = 98.0, 108.0, 78.5
SOUTH_LIMIT = 65.9
WEST_LIMIT = 68.0  # official western edge of the Northern Sea Route
EAST_LIMIT = 192.0  # Bering Strait, counted eastward from Greenwich

# The four seas along the route: west edge, east edge (degrees east), south edge.
SEAS = {
    "kara": (68.0, 100.0, 68.0),
    "laptev": (100.0, 140.0, 70.0),
    "east_siberian": (140.0, 180.0, 68.0),
    "chukchi": (180.0, 192.0, 66.0),
}


@dataclass(frozen=True)
class Grid:
    latitude: np.ndarray
    longitude: np.ndarray  # 0 to 360, eastward
    ocean: np.ndarray
    x_km: np.ndarray
    y_km: np.ndarray

    @property
    def navigable(self) -> np.ndarray:
        """Ocean cells a transit may use."""
        in_strait = (self.longitude >= STRAIT_WEST) & (self.longitude <= STRAIT_EAST)
        north_limit = np.where(in_strait, STRAIT_NORTH_LIMIT, NORTH_LIMIT)
        return (
            self.ocean
            & (self.latitude >= SOUTH_LIMIT)
            & (self.latitude < north_limit)
            & (self.longitude >= WEST_LIMIT)
            & (self.longitude <= EAST_LIMIT)
        )

    @property
    def west_gate(self) -> np.ndarray:
        """Kara Sea cells on the western edge of the route."""
        return self.navigable & (self.longitude <= WEST_LIMIT + 2) & (self.latitude > 70)

    @property
    def east_gate(self) -> np.ndarray:
        """Bering Strait cells."""
        return self.navigable & (self.latitude < 66.6) & (self.longitude > 188)

    def sea(self, name: str) -> np.ndarray:
        west, east, south = SEAS[name]
        return (
            self.ocean
            & (self.longitude >= west)
            & (self.longitude < east)
            & (self.latitude >= south)
            & (self.latitude < NORTH_LIMIT)
        )


def load_grid(path: Path) -> Grid:
    with xr.open_dataset(path) as ds:
        cut = ds.isel(y=WINDOW_ROWS, x=WINDOW_COLUMNS)
        return Grid(
            latitude=cut.latitude.values,
            longitude=cut.longitude.values % 360,
            ocean=cut.surface_type.values == OCEAN,
            x_km=cut.x.values / 1000,
            y_km=cut.y.values / 1000,
        )

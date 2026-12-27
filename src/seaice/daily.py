"""The daily table: one row per day, small enough to keep in git."""

import csv
from collections.abc import Iterable
from dataclasses import astuple, dataclass, fields
from datetime import date
from pathlib import Path

import numpy as np
import xarray as xr

from seaice.grid import SEAS, WINDOW_COLUMNS, WINDOW_ROWS, Grid
from seaice.route import is_open

MISSING_CODE = 255
MAX_PERCENT = 100


@dataclass(frozen=True)
class DayRow:
    day: date
    open: bool
    kara: float | None  # mean ice cover of each sea, percent; None on days without data
    laptev: float | None
    east_siberian: float | None
    chukchi: float | None
    final: bool  # False while the row still rests on near-real-time data


def read_ice_file(path: Path) -> tuple[list[date], np.ndarray]:
    """Days and ice cover in percent (uint8, 255 = land or missing) for the route window."""
    with xr.open_dataset(path, mask_and_scale=False) as ds:
        ice = ds["cdr_seaice_conc"].isel(y=WINDOW_ROWS, x=WINDOW_COLUMNS).values
        days = [t.astype("datetime64[D]").astype(object) for t in ds["time"].values]
    return days, ice


def summarise_day(day: date, ice: np.ndarray, grid: Grid, final: bool) -> DayRow:
    means = {name: sea_mean(ice, grid.sea(name)) for name in SEAS}
    return DayRow(
        day=day,
        open=is_open(ice, grid.navigable, grid.west_gate, grid.east_gate),
        final=final,
        **means,
    )


def sea_mean(ice: np.ndarray, cells: np.ndarray) -> float | None:
    """Mean ice cover, or None when most of the map is blank (as in July and August 1984)."""
    values = ice[cells]
    valid = values[values <= MAX_PERCENT]
    if valid.size < values.size / 2:
        return None
    return round(float(valid.mean()), 2)


def merge(old: Iterable[DayRow], new: Iterable[DayRow]) -> list[DayRow]:
    """New rows replace old ones for the same day, but quick data never replaces final data."""
    kept = {r.day: r for r in old}
    settled = {day for day, r in kept.items() if r.final}
    accepted = {r.day: r for r in new if r.final or r.day not in settled}
    rows = kept | accepted
    return [rows[day] for day in sorted(rows)]


def write_table(rows: Iterable[DayRow], path: Path) -> None:
    with path.open("w", newline="") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow([f.name for f in fields(DayRow)])
        for row in rows:
            writer.writerow([int(v) if isinstance(v, bool) else v for v in astuple(row)])


def _number(text: str) -> float | None:
    return float(text) if text else None


def read_table(path: Path) -> list[DayRow]:
    with path.open(newline="") as src:
        return [
            DayRow(
                day=date.fromisoformat(r["day"]),
                open=r["open"] == "1",
                kara=_number(r["kara"]),
                laptev=_number(r["laptev"]),
                east_siberian=_number(r["east_siberian"]),
                chukchi=_number(r["chukchi"]),
                final=r["final"] == "1",
            )
            for r in csv.DictReader(src)
        ]

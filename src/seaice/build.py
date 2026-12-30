"""Makes and refreshes the daily table from satellite files."""

from concurrent.futures import ProcessPoolExecutor
from datetime import date, timedelta
from pathlib import Path

from seaice import paths
from seaice.daily import DayRow, merge, read_ice_file, read_table, summarise_day, write_table
from seaice.download import (
    FINAL_YEARLY_URL,
    GRID_URL,
    DailyFile,
    fetch,
    list_daily_files,
    list_yearly_files,
)
from seaice.grid import load_grid

WORKERS = 4


def rows_from_file(path: Path, final: bool = True) -> list[DayRow]:
    grid = load_grid(paths.GRID)
    days, ice = read_ice_file(path)
    return [summarise_day(day, ice[i], grid, final) for i, day in enumerate(days)]


def build_history() -> list[DayRow]:
    """Everything since 1978. About 4 GB of downloads the first time."""
    fetch(GRID_URL, paths.GRID)
    files = [
        fetch(f"{FINAL_YEARLY_URL}/{name}", paths.YEARLY / name)
        for name in list_yearly_files().values()
    ]
    with ProcessPoolExecutor(WORKERS) as pool:
        rows = [row for part in pool.map(rows_from_file, files) for row in part]
    table = fill_gaps(merge([], rows))
    write_table(table, paths.DAILY_TABLE)
    return table


def files_needed(table: list[DayRow], available: list[DailyFile]) -> list[DailyFile]:
    """Days not in the table yet, blank days, and quick days that now have a final version."""
    have = {row.day: row for row in table if row.final or row.kara is not None}
    return [f for f in available if f.day not in have or (f.final and not have[f.day].final)]


def update(today: date) -> tuple[list[DayRow], list[DailyFile]]:
    """Add the days since the last run. A few megabytes a week."""
    fetch(GRID_URL, paths.GRID)
    table = read_table(paths.DAILY_TABLE)
    oldest_open = min((r.day for r in table if not r.final), default=table[-1].day)
    years = range(oldest_open.year, today.year + 1)
    available = [f for year in years for f in list_daily_files(year)]
    needed = files_needed(table, available)
    new = [row for f in needed for row in _rows_for(f)]
    merged = fill_gaps(merge(table, new))
    return merged, [f for f in available if f.day.year == merged[-1].day.year]


def _rows_for(file: DailyFile) -> list[DayRow]:
    path = fetch(file.url, paths.DAILY / file.url.rsplit("/", 1)[1])
    rows = rows_from_file(path, file.final)
    if [r.day for r in rows] != [file.day]:
        raise ValueError(f"{path.name} does not hold the day its name says")
    return rows


def fill_gaps(table: list[DayRow]) -> list[DayRow]:
    """Add blank rows for days the satellite missed. They are refetched if data turns up later."""
    blanks = [
        DayRow(a.day + timedelta(days=n), False, None, None, None, None, final=False)
        for a, b in zip(table, table[1:], strict=False)
        for n in range(1, (b.day - a.day).days)
    ]
    return merge(table, blanks)

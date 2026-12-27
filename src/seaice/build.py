"""Makes and refreshes the daily table from satellite files."""

import os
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

LONGEST_GAP_DAYS = 7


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
    with ProcessPoolExecutor(max(1, (os.cpu_count() or 2) - 2)) as pool:
        rows = [row for part in pool.map(rows_from_file, files) for row in part]
    table = fill_gaps(merge([], rows))
    write_table(table, paths.DAILY_TABLE)
    return table


def files_needed(table: list[DayRow], available: list[DailyFile]) -> list[DailyFile]:
    """Days not in the table yet, plus quick days that now have a final version."""
    have = {row.day: row.final for row in table}
    return [f for f in available if f.day not in have or (f.final and not have[f.day])]


def update(today: date) -> list[DayRow]:
    """Add the days since the last run. A few megabytes a week."""
    fetch(GRID_URL, paths.GRID)
    table = read_table(paths.DAILY_TABLE)
    oldest_open = min((r.day for r in table if not r.final), default=table[-1].day)
    years = range(oldest_open.year, today.year + 1)
    needed = files_needed(table, [f for year in years for f in list_daily_files(year)])
    new = [row for f in needed for row in _rows_for(f)]
    merged = fill_gaps(merge(table, new))
    write_table(merged, paths.DAILY_TABLE)
    return merged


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
        for n in range(1, _gap_length(a, b) + 1)
    ]
    return merge(table, blanks)


def _gap_length(before: DayRow, after: DayRow) -> int:
    gap = (after.day - before.day).days - 1
    if gap > LONGEST_GAP_DAYS:
        raise ValueError(f"{gap} days missing after {before.day}, too many to leave blank")
    return gap

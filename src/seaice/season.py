"""Turns daily open flags into one number a year: days the route was open."""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date

import numpy as np

from seaice.daily import DayRow
from seaice.route import smooth

FIRST_YEAR = 1979
SEASON_START = (6, 1)
SEASON_END = (11, 30)


@dataclass(frozen=True)
class Season:
    year: int
    open_days: int
    first_open: date | None
    last_open: date | None
    complete: bool  # True once the table reaches November 30


def season(rows: Iterable[DayRow], year: int) -> Season:
    start, end = date(year, *SEASON_START), date(year, *SEASON_END)
    days = [r for r in rows if start <= r.day <= end]
    flags = smooth(np.array([r.open for r in days], dtype=bool))
    open_dates = [r.day for r, is_open in zip(days, flags, strict=True) if is_open]
    return Season(
        year=year,
        open_days=len(open_dates),
        first_open=open_dates[0] if open_dates else None,
        last_open=open_dates[-1] if open_dates else None,
        complete=bool(days) and days[-1].day == end,
    )


def all_seasons(rows: list[DayRow]) -> list[Season]:
    """Every season from 1979 on that has started."""
    last_day = rows[-1].day
    years = range(FIRST_YEAR, last_day.year + 1)
    return [season(rows, year) for year in years if last_day >= date(year, *SEASON_START)]

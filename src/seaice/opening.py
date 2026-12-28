"""When the route opens. The rules are fixed in docs/price-test.md."""

from collections.abc import Iterable, Mapping
from datetime import date

import numpy as np

from seaice.forecast import FIRST_TRAINING_YEAR, TREND_YEARS, Inputs, expected_miss
from seaice.season import SEASON_START, Season

Openings = Mapping[int, float]  # year to days after June 1, only for summers that opened


def opening_days(seasons: Iterable[Season]) -> dict[int, float]:
    return {
        s.year: (s.first_open - date(s.year, *SEASON_START)).days for s in seasons if s.first_open
    }


def average_opening(openings: Openings, year: int) -> float:
    """Over the 20 summers before, leaving out those that never opened."""
    past = [day for y, day in openings.items() if year - TREND_YEARS <= y < year]
    if not past:
        raise ValueError(f"the route did not open in the {TREND_YEARS} summers before {year}")
    return float(np.mean(past))


def ridge_opening(distances: Inputs, openings: Openings, year: int) -> float:
    """The average date plus the miss that the ice maps point to, from earlier summers only."""
    opened = [y for y in sorted(openings) if FIRST_TRAINING_YEAR < y < year and y in distances]
    miss = {y: openings[y] - average_opening(openings, y) for y in opened}
    return average_opening(openings, year) + expected_miss(distances, miss, year)

"""Forecasts of the number of open days. The rules are fixed in docs/method.md."""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import date, timedelta

import numpy as np
from sklearn.linear_model import RidgeCV
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from seaice.daily import DayRow
from seaice.season import FIRST_YEAR

TREND_YEARS = 20
FIRST_TRAINING_YEAR = 1995
LONGEST_SEASON = 183  # June 1 to November 30
PENALTIES = np.logspace(-1, 4, 11)
INPUT_SEAS = ("kara", "laptev", "east_siberian", "chukchi")
SURVIVOR_SEAS = ("laptev", "east_siberian")  # where last September's ice matters

Inputs = Mapping[int, tuple[float, ...]]


class NotEnoughData(ValueError):
    """The satellite missed too many of the days an input is measured on."""


@dataclass(frozen=True)
class IssueDate:
    """A day of the year on which forecasts are saved."""

    name: str
    month: int
    window_start: tuple[int, int]
    window_end: tuple[int, int]

    def day(self, year: int) -> date:
        return date(year, self.month, 1)

    def window(self, year: int) -> tuple[date, date]:
        return date(year, *self.window_start), date(year, *self.window_end)


JUNE = IssueDate("june", 6, (5, 15), (5, 24))
JULY = IssueDate("july", 7, (6, 14), (6, 23))
ISSUE_DATES = (JUNE, JULY)


def trend_line(values: Mapping[int, float], year: int) -> float:
    """Straight line through the 20 years before `year`, read off at `year`."""
    past = [y for y in sorted(values) if y < year][-TREND_YEARS:]
    if len(past) < 2:
        raise ValueError(f"not enough years before {year} for a trend line")
    offsets = np.array(past, dtype=float) - year  # so the intercept is the value at `year`
    return float(np.polyfit(offsets, [values[y] for y in past], 1)[1])


def season_trend(open_days: Mapping[int, float], year: int) -> float:
    return _in_season(trend_line(open_days, year))


def _in_season(days: float) -> float:
    return float(np.clip(days, 0, LONGEST_SEASON))


def mean_ice(by_day: Mapping[date, DayRow], sea: str, start: date, end: date) -> float:
    length = (end - start).days + 1
    rows = (by_day.get(start + timedelta(days=n)) for n in range(length))
    values = [v for r in rows if r is not None and (v := getattr(r, sea)) is not None]
    if len(values) <= length / 2:
        raise NotEnoughData(f"only {len(values)} of {length} days have data, {start} to {end}")
    return float(np.mean(values))


def ice_inputs(rows: Iterable[DayRow], issue: IssueDate) -> Inputs:
    """The five raw inputs for each year. Years with too little satellite data are left out."""
    by_day = {r.day: r for r in rows}
    last_year = max(by_day).year
    years = [y for y in range(FIRST_YEAR + 1, last_year + 1) if issue.window(y)[1] in by_day]
    measured = {y: _inputs_for_year(by_day, issue, y) for y in years}
    return {y: values for y, values in measured.items() if values is not None}


def _inputs_for_year(
    by_day: Mapping[date, DayRow], issue: IssueDate, year: int
) -> tuple[float, ...] | None:
    september = (date(year - 1, 9, 1), date(year - 1, 9, 30))
    try:
        spring = [mean_ice(by_day, sea, *issue.window(year)) for sea in INPUT_SEAS]
        survivors = np.mean([mean_ice(by_day, sea, *september) for sea in SURVIVOR_SEAS])
    except NotEnoughData:
        return None
    return (*spring, float(survivors))


def distance_from_trend(inputs: Inputs, year: int) -> tuple[float, ...]:
    """Rounded, so that rounding noise in a flat series is not scaled up into a signal."""
    columns = range(len(inputs[year]))
    return tuple(
        round(inputs[year][c] - trend_line({y: row[c] for y, row in inputs.items()}, year), 6)
        for c in columns
    )


def ridge_forecast(inputs: Inputs, open_days: Mapping[int, float], year: int) -> float:
    """Trend line plus the miss that ridge regression expects, from earlier years only.

    Without ice inputs for the year there is nothing to add, so it is the trend line.
    """
    if year not in inputs:
        return season_trend(open_days, year)
    years = [y for y in range(FIRST_TRAINING_YEAR, year + 1) if y in inputs]
    return forecast_from_distances(
        {y: distance_from_trend(inputs, y) for y in years}, open_days, year
    )


def forecast_from_distances(distances: Inputs, open_days: Mapping[int, float], year: int) -> float:
    training = [y for y in distances if y < year and y in open_days]
    miss = {y: open_days[y] - season_trend(open_days, y) for y in training}
    return _in_season(season_trend(open_days, year) + expected_miss(distances, miss, year))


def expected_miss(distances: Inputs, past_miss: Mapping[int, float], year: int) -> float:
    """How far the plain estimate for `year` should be off, learned from its past misses."""
    model = make_pipeline(
        StandardScaler(with_mean=False), RidgeCV(alphas=PENALTIES, fit_intercept=False)
    ).fit(np.array([distances[y] for y in past_miss]), np.array(list(past_miss.values())))
    return float(model.predict([distances[year]])[0])

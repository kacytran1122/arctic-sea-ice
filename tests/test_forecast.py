from datetime import date, timedelta

import numpy as np
import pytest

from seaice.daily import DayRow
from seaice.forecast import (
    JULY,
    JUNE,
    ice_inputs,
    mean_ice,
    ridge_forecast,
    season_trend,
    trend_line,
)


def made_up_rows(first: int, last: int, seed: int = 1) -> list[DayRow]:
    rng = np.random.default_rng(seed)
    level = {y: rng.uniform(40, 95, 4).round(2) for y in range(first, last + 1)}
    day, rows = date(first, 1, 1), []
    while day.year <= last:
        rows.append(DayRow(day, False, *map(float, level[day.year]), final=True))
        day += timedelta(days=1)
    return rows


ROWS = made_up_rows(1979, 2012)
DAYS = {
    y: float(d)
    for y, d in zip(range(1979, 2013), np.random.default_rng(2).integers(0, 90, 34), strict=True)
}


def test_trend_line_extends_a_straight_line_by_one_year():
    assert trend_line({y: 2.0 * (y - 1990) for y in range(1990, 2015)}, 2015) == pytest.approx(50)


def test_trend_line_uses_only_the_previous_twenty_years():
    values = {y: 0.0 for y in range(1979, 1990)} | {y: 30.0 for y in range(1990, 2010)}
    assert trend_line(values, 2010) == pytest.approx(30)


def test_trend_line_ignores_the_year_itself_and_later_years():
    past = {y: float(y - 1990) for y in range(1990, 2010)}
    assert trend_line(past | {2010: 999.0, 2011: 999.0}, 2010) == trend_line(past, 2010)


def test_season_trend_never_goes_below_zero_days():
    assert season_trend({y: float(2010 - y) for y in range(1990, 2010)}, 2015) == 0


def test_inputs_come_from_the_ten_days_that_end_eight_days_before_the_forecast():
    assert JUNE.window(2020) == (date(2020, 5, 15), date(2020, 5, 24))
    assert JULY.window(2020) == (date(2020, 6, 14), date(2020, 6, 23))


def test_mean_ice_skips_blank_days():
    rows = [
        DayRow(date(2020, 5, 15), False, 80.0, 1.0, 1.0, 1.0, True),
        DayRow(date(2020, 5, 16), False, None, None, None, None, False),
        DayRow(date(2020, 5, 17), False, 90.0, 1.0, 1.0, 1.0, True),
    ]
    by_day = {r.day: r for r in rows}
    assert mean_ice(by_day, "kara", date(2020, 5, 15), date(2020, 5, 17)) == 85.0


def test_mean_ice_needs_most_of_its_days():
    by_day = {date(2020, 5, 15): DayRow(date(2020, 5, 15), False, 80.0, 1.0, 1.0, 1.0, True)}
    with pytest.raises(ValueError, match="only 1 of 10 days"):
        mean_ice(by_day, "kara", date(2020, 5, 15), date(2020, 5, 24))


def test_changing_the_future_does_not_change_a_past_forecast():
    inputs = ice_inputs(ROWS, JULY)
    before = ridge_forecast(inputs, DAYS, 2008)
    changed_rows = [r for r in ROWS if r.day <= JULY.window(2008)[1]] + [
        DayRow(r.day, True, 1.0, 1.0, 1.0, 1.0, True) for r in ROWS if r.day > JULY.window(2008)[1]
    ]
    changed_days = {y: (d if y < 2008 else 183.0) for y, d in DAYS.items()}
    after = ridge_forecast(ice_inputs(changed_rows, JULY), changed_days, 2008)
    assert after == pytest.approx(before)


def test_forecast_stays_on_the_trend_when_ice_matches_its_own_trend():
    flat = [DayRow(r.day, False, 80.0, 90.0, 95.0, 70.0, True) for r in ROWS]
    forecast = ridge_forecast(ice_inputs(flat, JUNE), DAYS, 2010)
    assert forecast == pytest.approx(season_trend(DAYS, 2010))


def test_forecast_learns_a_real_signal():
    inputs = ice_inputs(ROWS, JULY)
    kara = {y: row[0] for y, row in inputs.items()}
    days = {y: 60.0 - (kara[y] - 67.0) for y in inputs}
    ridge_miss = [abs(ridge_forecast(inputs, days, y) - days[y]) for y in range(2005, 2013)]
    trend_miss = [abs(season_trend(days, y) - days[y]) for y in range(2005, 2013)]
    assert np.mean(ridge_miss) < 0.5 * np.mean(trend_miss)

from datetime import date, timedelta

from seaice.daily import DayRow
from seaice.season import all_seasons, season


def year_rows(year: int, open_from: date, open_to: date, last: date | None = None):
    day, last = date(year, 1, 1), last or date(year, 12, 31)
    rows = []
    while day <= last:
        rows = [*rows, DayRow(day, open_from <= day <= open_to, 50.0, 50.0, 50.0, 50.0, True)]
        day += timedelta(days=1)
    return rows


def test_counts_open_days_and_dates():
    result = season(year_rows(2020, date(2020, 8, 1), date(2020, 9, 30)), 2020)
    assert result.open_days == 61
    assert (result.first_open, result.last_open) == (date(2020, 8, 1), date(2020, 9, 30))
    assert result.complete


def test_a_closed_year_counts_zero():
    result = season(year_rows(1985, date(1986, 1, 1), date(1986, 1, 1)), 1985)
    assert (result.open_days, result.first_open) == (0, None)


def test_open_days_outside_june_to_november_do_not_count():
    result = season(year_rows(2020, date(2020, 12, 1), date(2020, 12, 31)), 2020)
    assert result.open_days == 0


def test_a_season_in_progress_is_not_complete():
    rows = year_rows(2027, date(2027, 8, 1), date(2027, 9, 30), last=date(2027, 8, 10))
    assert not season(rows, 2027).complete


def test_all_seasons_starts_in_1979():
    rows = year_rows(1978, date(1978, 8, 1), date(1978, 8, 9)) + year_rows(
        1979, date(1979, 8, 1), date(1979, 8, 9)
    )
    assert [s.year for s in all_seasons(rows)] == [1979]

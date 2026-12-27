from dataclasses import replace
from datetime import date

import pytest

from seaice.contract import Price
from seaice.ledger import SavedForecast, due_now, load_all, missed, save

FORECAST = SavedForecast(
    year=2027,
    issue="june",
    due="2027-06-01",
    saved_on="2027-06-01",
    trend=62.0,
    ridge=58.5,
    published="ridge",
    price=Price(100_000.0, 60_000.0, 150_000.0, 0.4),
    inputs={"kara": 80.0},
    inputs_final=True,
)


def test_a_saved_forecast_reads_back_the_same(tmp_path):
    save(tmp_path, FORECAST)
    assert load_all(tmp_path) == [FORECAST]


def test_a_saved_forecast_can_never_be_overwritten(tmp_path):
    save(tmp_path, FORECAST)
    with pytest.raises(FileExistsError):
        save(tmp_path, replace(FORECAST, ridge=99.0))
    assert load_all(tmp_path) == [FORECAST]


def test_june_comes_before_july(tmp_path):
    save(tmp_path, replace(FORECAST, issue="july"))
    save(tmp_path, FORECAST)
    assert [f.issue for f in load_all(tmp_path)] == ["june", "july"]


@pytest.mark.parametrize(
    ("today", "expected"),
    [
        (date(2027, 5, 31), []),
        (date(2027, 6, 1), ["june"]),
        (date(2027, 6, 20), ["june"]),
        (date(2027, 7, 1), ["june", "july"]),
        (date(2027, 7, 31), ["june", "july"]),
        (date(2027, 8, 1), []),
        (date(2027, 12, 27), []),
    ],
)
def test_a_late_forecast_can_be_saved_until_the_end_of_july(tmp_path, today, expected):
    assert [i.name for i in due_now(tmp_path, today)] == expected


def test_a_forecast_already_saved_is_not_due_again(tmp_path):
    save(tmp_path, FORECAST)
    assert due_now(tmp_path, date(2027, 6, 2)) == []


def test_the_published_number_follows_the_rule():
    assert FORECAST.days == 58.5
    assert replace(FORECAST, published="trend").days == 62.0


def test_a_missed_forecast_is_reported(tmp_path):
    save(tmp_path, FORECAST)
    assert missed(tmp_path, date(2027, 7, 31)) == []
    assert missed(tmp_path, date(2027, 8, 2)) == ["july"]


def test_years_before_the_project_do_not_count_as_missed(tmp_path):
    assert missed(tmp_path, date(2026, 12, 27)) == []

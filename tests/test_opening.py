from datetime import date

import pytest

from seaice.opening import average_opening, opening_days, ridge_opening
from seaice.season import Season


def summer(year, first=None):
    return Season(year, 30 if first else 0, first, first, True)


def test_counts_days_from_june_1_and_leaves_out_shut_summers():
    found = opening_days([summer(2006), summer(2020, date(2020, 7, 17)), summer(2021)])
    assert found == {2020: 46}


def test_unfinished_summers_count_once_the_route_has_opened():
    running = Season(2027, 3, date(2027, 8, 10), date(2027, 8, 12), False)
    assert opening_days([running]) == {2027: 70}


def test_average_uses_only_the_twenty_summers_before():
    openings = {1995: 10, 2008: 90, 2010: 80, 2026: 70, 2027: 0}
    assert average_opening(openings, 2027) == pytest.approx(80)


def test_no_earlier_opening_is_an_error():
    with pytest.raises(ValueError, match="2005"):
        average_opening({2010: 80}, 2005)


def test_ridge_returns_the_average_when_the_ice_says_nothing():
    openings = {y: 80 + (y % 3) for y in range(1995, 2012)}
    flat = {y: (0.0,) * 5 for y in range(1995, 2013)}
    assert ridge_opening(flat, openings, 2012) == pytest.approx(average_opening(openings, 2012))

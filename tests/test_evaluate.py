import numpy as np
import pytest

from seaice.evaluate import PastForecast, measure_skill, ninety_percent_range


def test_skill_compares_average_misses():
    past = [PastForecast(2007, 50, 60, 55), PastForecast(2008, 40, 20, 40)]
    skill = measure_skill(past)
    assert (skill.trend_miss, skill.ridge_miss, skill.gain) == (15, 2.5, 12.5)
    assert skill.years_ridge_closer == 2


def test_a_clear_gain_every_year_counts_as_better():
    past = [PastForecast(y, 50, 70, 52) for y in range(2007, 2027)]
    assert measure_skill(past).ridge_is_better


def test_a_mixed_record_does_not_count_as_better():
    past = [PastForecast(y, 50, 70, 50 if y % 2 else 90) for y in range(2007, 2027)]
    skill = measure_skill(past)
    assert skill.gain_low < 0 < skill.gain_high
    assert not skill.ridge_is_better


def test_range_is_the_same_on_every_run():
    values = np.arange(20)
    assert ninety_percent_range(values) == ninety_percent_range(values)


def test_range_surrounds_the_average():
    low, high = ninety_percent_range(np.arange(20))
    assert low < 9.5 < high
    assert ninety_percent_range(np.full(20, 3.0)) == pytest.approx((3.0, 3.0))

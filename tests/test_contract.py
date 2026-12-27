import numpy as np
import pytest

from seaice.contract import payout, price, seasons_around


def test_pays_nothing_at_or_above_sixty_days():
    assert payout(np.array([60, 61, 105])).tolist() == [0, 0, 0]


def test_pays_ten_thousand_dollars_a_missing_day():
    assert payout(51.0) == 90_000


def test_pays_the_most_when_the_route_never_opens():
    assert payout(0.0) == 600_000


def test_price_is_the_average_payout():
    result = price(np.array([50, 70]))
    assert result.expected == 50_000
    assert result.chance_of_payout == 0.5


def test_price_needs_at_least_one_season():
    with pytest.raises(ValueError, match="without any"):
        price(np.array([]))


def test_price_range_surrounds_the_price():
    result = price(np.arange(20, 80, 3))
    assert result.low < result.expected < result.high


def test_possible_seasons_repeat_past_misses_around_the_forecast():
    around = seasons_around(60, actual=np.array([50, 70, 0]), forecasts=np.array([40, 90, 80]))
    assert around.tolist() == [70, 40, 0]

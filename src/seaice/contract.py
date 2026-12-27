"""The contract: it pays for every day the open season falls short of 60 days."""

from dataclasses import dataclass

import numpy as np

from seaice.evaluate import ninety_percent_range
from seaice.forecast import LONGEST_SEASON

STRIKE_DAYS = 60
DOLLARS_PER_DAY = 10_000


@dataclass(frozen=True)
class Price:
    expected: float  # average payout, dollars. No profit margin or interest added
    low: float  # 90% range from redrawing the years
    high: float
    chance_of_payout: float


def payout(open_days: np.ndarray | float) -> np.ndarray:
    """Dollars paid. The most it can pay is 60 days' worth, when the route never opens."""
    shortfall = np.maximum(STRIKE_DAYS - np.asarray(open_days, dtype=float), 0.0)
    return shortfall * DOLLARS_PER_DAY


def price(possible_seasons: np.ndarray) -> Price:
    """Average payout over a set of equally likely season lengths."""
    seasons = np.asarray(possible_seasons, dtype=float)
    if seasons.size == 0:
        raise ValueError("cannot price a contract without any possible seasons")
    paid = payout(seasons)
    low, high = ninety_percent_range(paid)
    return Price(float(paid.mean()), low, high, float((paid > 0).mean()))


def seasons_around(forecast: float, actual: np.ndarray, forecasts: np.ndarray) -> np.ndarray:
    """What the season could be if this forecast misses the way past ones did."""
    misses = np.asarray(actual, dtype=float) - np.asarray(forecasts, dtype=float)
    return np.clip(forecast + misses, 0, LONGEST_SEASON)

"""The contract: it pays for every day the open season falls short of 60 days."""

from dataclasses import dataclass

import numpy as np

STRIKE_DAYS = 60
DOLLARS_PER_DAY = 10_000


@dataclass(frozen=True)
class Price:
    expected: float  # average payout, dollars. No profit margin or interest added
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
    return Price(expected=float(paid.mean()), chance_of_payout=float((paid > 0).mean()))

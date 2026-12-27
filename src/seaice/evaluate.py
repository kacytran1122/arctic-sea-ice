"""Tests the forecasts on past years, one year ahead at a time."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

import numpy as np

from seaice.forecast import Inputs, ridge_forecast, season_trend

TEST_YEARS = tuple(range(2007, 2027))  # fixed in docs/method.md
SECOND_LOOK_YEARS = tuple(range(1999, 2027))
REDRAWS = 10_000
SEED = 2026
LOW, HIGH = 5, 95  # percentiles that bound a 90% range


@dataclass(frozen=True)
class PastForecast:
    year: int
    actual: float
    trend: float
    ridge: float


@dataclass(frozen=True)
class Skill:
    trend_miss: float  # average miss in days
    ridge_miss: float
    gain: float  # positive when ridge misses by less
    gain_low: float
    gain_high: float
    years_ridge_closer: int
    years: int

    @property
    def ridge_is_better(self) -> bool:
        return self.gain_low > 0


def past_forecasts(
    inputs: Inputs, open_days: Mapping[int, float], years: Sequence[int]
) -> list[PastForecast]:
    return [
        PastForecast(
            year=y,
            actual=open_days[y],
            trend=season_trend(open_days, y),
            ridge=ridge_forecast(inputs, open_days, y),
        )
        for y in years
    ]


def redrawn_means(values: np.ndarray) -> np.ndarray:
    """Averages of the values redrawn with replacement, to show how much luck matters."""
    rng = np.random.default_rng(SEED)
    picks = rng.integers(0, len(values), size=(REDRAWS, len(values)))
    return np.asarray(values, dtype=float)[picks].mean(axis=1)


def ninety_percent_range(values: np.ndarray) -> tuple[float, float]:
    low, high = np.percentile(redrawn_means(values), [LOW, HIGH])
    return float(low), float(high)


def measure_skill(past: Sequence[PastForecast]) -> Skill:
    trend = np.array([abs(p.trend - p.actual) for p in past])
    ridge = np.array([abs(p.ridge - p.actual) for p in past])
    low, high = ninety_percent_range(trend - ridge)
    return Skill(
        trend_miss=float(trend.mean()),
        ridge_miss=float(ridge.mean()),
        gain=float((trend - ridge).mean()),
        gain_low=low,
        gain_high=high,
        years_ridge_closer=int((ridge < trend).sum()),
        years=len(past),
    )

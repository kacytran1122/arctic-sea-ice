"""Do gas and freight prices follow the Arctic season? The rules are fixed in docs/price-test.md."""

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from math import log

import numpy as np
from scipy.stats import rankdata

from seaice.forecast import season_trend
from seaice.prices import PriceTable

SHUFFLES = 100_000
SEED = 2026
LUCK_LIMIT = 0.05
LUCK_LIMIT_WITHOUT_A_YEAR = 0.10
MAY = 5
LATE_SUMMER = (8, 9, 10)
ROUNDING = 1e-8  # so that equal links count as equal

EFFECT_STEP = 0.01  # log price change per 10 open days
LARGEST_EFFECT = 3.0
EFFECT_SHUFFLES = 1_000
CAUGHT_OFTEN_ENOUGH = 0.8

Signal = Mapping[int, float]


@dataclass(frozen=True)
class Question:
    price: str
    first_year: int
    direction: int  # +1 if a longer season should raise the price, -1 if it should lower it


QUESTIONS = (
    Question("gas_europe", 2018, +1),
    Question("gas_gap", 2018, -1),
    Question("bulk_freight", 2010, -1),
    Question("sea_freight", 2010, -1),
)


@dataclass(frozen=True)
class PriceLink:
    name: str
    first_year: int
    direction: int
    summers: int
    link: float  # rank correlation, positive in the expected direction
    luck: float  # share of shuffles with a link at least as strong
    luck_corrected: float  # the same, after allowing for four tests
    worst_without_a_year: float
    placebo_luck: float  # the same test on the summer before

    @property
    def found(self) -> bool:
        return (
            self.luck_corrected < LUCK_LIMIT
            and self.worst_without_a_year < LUCK_LIMIT_WITHOUT_A_YEAR
            and self.placebo_luck >= LUCK_LIMIT
        )


def season_signal(open_days: Mapping[int, float], years: Iterable[int]) -> dict[int, float]:
    """How much longer each season was than its trend line said."""
    return {y: open_days[y] - season_trend(open_days, y) for y in years}


def _level(table: PriceTable, name: str, month: str) -> float:
    """A price on a log scale, so that differences are percent changes."""
    known = table.get(month, {})
    if name == "gas_gap":
        return _level(table, "gas_asia", month) - _level(table, "gas_europe", month)
    if name not in known:
        raise KeyError(f"no {name} price for {month}")
    return known[name] / 100 if name == "bulk_freight" else log(known[name])


def summer_change(table: PriceTable, name: str, year: int, base_month: int) -> float:
    late = [_level(table, name, f"{year}-{month:02d}") for month in LATE_SUMMER]
    return float(np.mean(late)) - _level(table, name, f"{year}-{base_month:02d}")


def _correlation(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Row by row. A flat row has no link with anything."""
    a, b = (x - x.mean(axis=-1, keepdims=True) for x in (a, b))
    spread = np.sqrt((a**2).sum(axis=-1) * (b**2).sum(axis=-1))
    together = (a * b).sum(axis=-1)
    return np.divide(together, spread, out=np.zeros_like(together), where=spread > 0)


def _ranks(values: np.ndarray) -> np.ndarray:
    return rankdata(np.round(values, 9), axis=-1)  # rounded, so that equal values tie


def rank_link(signal: np.ndarray, change: np.ndarray, direction: int) -> float:
    return direction * float(_correlation(_ranks(signal), _ranks(change)[None])[0])


def _shuffled(values: np.ndarray, times: int) -> np.ndarray:
    return np.random.default_rng(SEED).permuted(np.tile(values, (times, 1)), axis=1)


def luck(signal: np.ndarray, change: np.ndarray, direction: int) -> float:
    """How often shuffled summers line up at least as well as the real ones."""
    real = rank_link(signal, change, direction)
    by_chance = direction * _correlation(_shuffled(_ranks(signal), SHUFFLES), _ranks(change)[None])
    return float((1 + (by_chance >= real - ROUNDING).sum()) / (1 + SHUFFLES))


def holm(chances: Sequence[float]) -> list[float]:
    """Corrects for running several tests at once."""
    order = np.argsort(chances)
    raised = [min(1.0, chances[i] * (len(chances) - n)) for n, i in enumerate(order)]
    settled = np.maximum.accumulate(raised)
    return [float(settled[place]) for place in np.argsort(order)]


def _arrays(
    table: PriceTable,
    name: str,
    signal: Signal,
    years: Sequence[int],
    base_month: int,
    lag: int = 0,
) -> tuple[np.ndarray, np.ndarray]:
    changes = [summer_change(table, name, y - lag, base_month) for y in years]
    return np.array([signal[y] for y in years]), np.array(changes)


def years_for(question: Question, signal: Signal) -> list[int]:
    return [y for y in sorted(signal) if y >= question.first_year]


def check_links(table: PriceTable, signal: Signal, base_month: int = MAY) -> list[PriceLink]:
    pairs = [_arrays(table, q.price, signal, years_for(q, signal), base_month) for q in QUESTIONS]
    chances = [luck(*pair, q.direction) for q, pair in zip(QUESTIONS, pairs, strict=True)]
    return [
        PriceLink(
            name=q.price,
            first_year=q.first_year,
            direction=q.direction,
            summers=len(ice),
            link=rank_link(ice, change, q.direction),
            luck=chance,
            luck_corrected=corrected,
            worst_without_a_year=max(
                luck(np.delete(ice, i), np.delete(change, i), q.direction) for i in range(len(ice))
            ),
            placebo_luck=luck(
                *_arrays(table, q.price, signal, years_for(q, signal), base_month, lag=1),
                q.direction,
            ),
        )
        for q, (ice, change), chance, corrected in zip(
            QUESTIONS, pairs, chances, holm(chances), strict=True
        )
    ]


def needed_link(summers: int, chance: float) -> float:
    """The weakest rank link that shuffled summers reach less often than `chance`."""
    ranks = np.arange(summers, dtype=float)
    by_chance = np.round(_correlation(_shuffled(ranks, SHUFFLES), ranks[None]), 9)
    links, times = np.unique(by_chance, return_counts=True)
    reached = (1 + times[::-1].cumsum()[::-1]) / (1 + SHUFFLES)
    return float(links[reached < chance].min())


def smallest_effect(signal: np.ndarray, change: np.ndarray, direction: int) -> float:
    """The smallest planted effect that the first two parts of the rule catch 80% of the time.

    In log price change per 10 open days. Returns infinity if even the largest one is missed.
    """
    summers = len(signal)
    need_all = needed_link(summers, LUCK_LIMIT / len(QUESTIONS))
    need = needed_link(summers - 1, LUCK_LIMIT_WITHOUT_A_YEAR) - ROUNDING
    planted = _shuffled(signal, EFFECT_SHUFFLES)

    def caught(effect: float) -> float:
        moved = change + direction * effect / 10 * planted
        ok = direction * _correlation(_ranks(planted), _ranks(moved)) >= need_all - ROUNDING
        for i in range(summers):
            rest = (np.delete(planted, i, axis=1), np.delete(moved, i, axis=1))
            ok &= direction * _correlation(_ranks(rest[0]), _ranks(rest[1])) >= need
        return float(ok.mean())

    steps = np.arange(1, round(LARGEST_EFFECT / EFFECT_STEP) + 1) * EFFECT_STEP
    return next((float(e) for e in steps if caught(e) >= CAUGHT_OFTEN_ENOUGH), float("inf"))

import math

import numpy as np
import pytest

from seaice.price_links import (
    check_links,
    holm,
    luck,
    needed_link,
    rank_link,
    season_signal,
    smallest_effect,
    summer_change,
)

YEARS = range(2010, 2027)
ORDER = np.random.default_rng(1).permutation(17)
SIGNAL = {y: float(v * 5 - 40) for y, v in zip(YEARS, ORDER, strict=True)}


def prices_moving(by_year, name="sea_freight"):
    """A price table where May is 100 and August to October moves by the given log change."""
    summer = {
        f"{y}-{m:02d}": {name: 100 * math.exp(change)}
        for y, change in by_year.items()
        for m in (8, 9, 10)
    }
    return summer | {f"{y}-05": {name: 100.0} for y in by_year}


def full_table(by_year):
    """Every series flat except deep sea freight."""
    names = ("gas_europe", "gas_asia", "gas_us", "bulk_freight")
    moving = prices_moving(by_year)
    return {month: known | dict.fromkeys(names, 5.0) for month, known in moving.items()}


def test_summer_change_compares_late_summer_with_may():
    table = prices_moving({2020: 0.25})
    assert summer_change(table, "sea_freight", 2020, 5) == pytest.approx(0.25)


def test_bulk_freight_is_already_in_percent():
    table = {"2020-05": {"bulk_freight": -20.0}} | {
        f"2020-{m:02d}": {"bulk_freight": 10.0} for m in (8, 9, 10)
    }
    assert summer_change(table, "bulk_freight", 2020, 5) == pytest.approx(0.30)


def test_the_gas_gap_is_asia_over_europe():
    table = {"2020-05": {"gas_asia": 6.0, "gas_europe": 3.0}} | {
        f"2020-{m:02d}": {"gas_asia": 6.0, "gas_europe": 6.0} for m in (8, 9, 10)
    }
    assert summer_change(table, "gas_gap", 2020, 5) == pytest.approx(-math.log(2))


def test_a_missing_month_is_an_error_and_not_a_guess():
    with pytest.raises(KeyError, match="gas_europe price for 2020"):
        summer_change({}, "gas_europe", 2020, 5)


def test_signal_is_the_season_minus_its_trend_line():
    open_days = {y: 2.0 * (y - 1990) for y in range(1990, 2020)} | {2020: 75.0}
    assert season_signal(open_days, [2020])[2020] == pytest.approx(15.0)


def test_rank_link_is_positive_in_the_expected_direction():
    rising = np.arange(6.0)
    assert rank_link(rising, -rising, direction=-1) == pytest.approx(1.0)
    assert rank_link(rising, rising, direction=-1) == pytest.approx(-1.0)


def test_luck_is_tiny_for_a_perfect_link_and_large_for_the_wrong_way_round():
    values = np.arange(17.0)
    assert luck(values, values, 1) < 0.001
    assert luck(values, values, -1) > 0.999


@pytest.mark.parametrize("summers", [9, 17])
def test_the_needed_link_passes_and_the_next_weaker_one_does_not(summers):
    chance, ranks = 0.0125, np.arange(float(summers))
    orders = np.random.default_rng(4).permuted(np.tile(ranks, (50_000, 1)), axis=1)
    by_link = {round(rank_link(ranks, order, 1), 6): order for order in orders[:20_000]}
    needed = round(needed_link(summers, chance), 6)
    weaker = max(link for link in by_link if link < needed)
    noise = 0.001  # what 100,000 shuffles can be off by
    assert luck(ranks, by_link[needed], 1) < chance + noise
    assert luck(ranks, by_link[weaker], 1) > chance - noise


def test_holm_multiplies_the_smallest_most_and_never_goes_back_down():
    assert holm([0.01, 0.04, 0.03, 0.9]) == pytest.approx([0.04, 0.09, 0.09, 0.9])


def test_finds_a_price_that_falls_in_long_seasons():
    previous = {2009: 0.0}
    table = full_table(previous | {y: -0.01 * s for y, s in SIGNAL.items()})
    result = {r.name: r for r in check_links(table, SIGNAL)}
    assert result["sea_freight"].found
    assert not result["bulk_freight"].found


def test_one_summer_cannot_carry_a_link_on_its_own():
    noise = np.random.default_rng(3).normal(0, 0.1, 17)
    table = full_table({2009: 0.0} | dict(zip(YEARS, noise, strict=True)))
    assert not any(r.found for r in check_links(table, SIGNAL))


def test_a_link_with_last_summers_price_is_a_warning_that_blocks_a_yes():
    """If the season also lines up with the price move the summer before, the match is not real."""
    drift = dict(enumerate(sorted(SIGNAL.values()), start=2010))
    steady = {y: -0.01 * i for i, y in enumerate(range(2009, 2027))}
    result = {r.name: r for r in check_links(full_table(steady), drift)}
    assert result["sea_freight"].luck_corrected < 0.05
    assert result["sea_freight"].placebo_luck < 0.05
    assert not result["sea_freight"].found


def test_noisier_prices_need_a_bigger_effect():
    rng = np.random.default_rng(5)
    signal = np.array(list(SIGNAL.values()))
    calm, wild = rng.normal(0, 0.02, 17), rng.normal(0, 0.2, 17)
    assert smallest_effect(signal, calm, 1) < smallest_effect(signal, wild, 1)

"""Runs the price test and the opening date test. The rules are fixed in docs/price-test.md.

Run it each December, once the season is over and October prices are out:
uv run python scripts/price_test.py            # downloads the newest prices first
uv run python scripts/price_test.py --offline  # uses data/prices.csv as it is
"""

import json
import sys
from dataclasses import asdict

import numpy as np

from seaice import paths
from seaice.daily import read_table
from seaice.evaluate import PastForecast, measure_skill
from seaice.forecast import FIRST_TRAINING_YEAR, ISSUE_DATES, distance_from_trend, ice_inputs
from seaice.opening import average_opening, opening_days, ridge_opening
from seaice.price_links import (
    LUCK_LIMIT,
    MAY,
    QUESTIONS,
    Question,
    check_links,
    holm,
    luck,
    needed_link,
    rank_link,
    season_signal,
    smallest_effect,
    summer_change,
    years_for,
)
from seaice.prices import download_prices, read_prices, write_prices
from seaice.publish import complete_open_days, track_record
from seaice.season import all_seasons

FIRST_OPENING_TEST = 2008
FIRST_SIGNAL_YEAR = 2010
BASE_MONTH = {"june": MAY, "july": MAY + 1}


def price_table():
    if "--offline" not in sys.argv:
        write_prices(paths.PRICES, download_prices())
    return read_prices(paths.PRICES)


def forecast_tests(name, table, forecasts) -> dict:
    """The second stage: do the saved-style forecasts line up with this price?"""
    question = next(q for q in QUESTIONS if q.price == name)
    tests = {}
    for issue, signal in forecasts.items():
        years = years_for(question, signal)
        ice = np.array([signal[y] for y in years])
        change = np.array([summer_change(table, name, y, BASE_MONTH[issue]) for y in years])
        tests[issue] = (
            rank_link(ice, change, question.direction),
            luck(ice, change, question.direction),
        )
    corrected = holm([chance for _, chance in tests.values()])
    return {
        issue: {"link": round(link, 2), "luck_corrected": round(chance, 3)}
        for (issue, (link, _)), chance in zip(tests.items(), corrected, strict=True)
    }


def link_json(result, table, signal, forecasts) -> dict:
    question = next(q for q in QUESTIONS if q.price == result.name)
    years = years_for(question, signal)
    ice = np.array([signal[y] for y in years])
    change = np.array([summer_change(table, result.name, y, MAY) for y in years])
    forecast = forecast_tests(result.name, table, forecasts)
    called = any(f["luck_corrected"] < LUCK_LIMIT for f in forecast.values())
    return {
        **{k: round(v, 4) if isinstance(v, float) else v for k, v in asdict(result).items()},
        "needed": round(needed_link(len(years), LUCK_LIMIT / len(QUESTIONS)), 2),
        "found": result.found,
        "forecast": forecast,
        "forecast_found": result.found and called,
        "change_per_10_days": round(10 * float(np.polyfit(ice, change, 1)[0]), 4),
        "smallest_effect": round(smallest_effect(ice, change, result.direction), 2),
        "years": [
            {"year": y, "signal": round(signal[y], 1), "change": round(float(c), 4)}
            for y, c in zip(years, change, strict=True)
        ],
    }


def described(table, signal) -> dict:
    """Prices that are reported but decide nothing."""
    result = {}
    for question in (Question("gas_asia", 2018, +1), Question("gas_us", 2018, +1)):
        years = years_for(question, signal)
        ice = np.array([signal[y] for y in years])
        change = np.array([summer_change(table, question.price, y, MAY) for y in years])
        result[question.price] = {
            "link": round(rank_link(ice, change, question.direction), 2),
            "luck": round(luck(ice, change, question.direction), 3),
        }
    return result


def opening_test(rows, seasons) -> dict:
    openings = opening_days(seasons)
    years = [y for y in openings if y >= FIRST_OPENING_TEST]
    target = max(s.year for s in seasons if s.complete) + 1
    tests = {}
    for issue in ISSUE_DATES:
        inputs = ice_inputs(rows, issue)
        distances = {y: distance_from_trend(inputs, y) for y in inputs if y >= FIRST_TRAINING_YEAR}
        past = [
            PastForecast(
                y, openings[y], average_opening(openings, y), ridge_opening(distances, openings, y)
            )
            for y in years
        ]
        skill = measure_skill(past)
        tests[issue.name] = asdict(skill) | {"ridgeIsBetter": skill.ridge_is_better}
    return {"average": round(average_opening(openings, target), 1), "target": target, **tests}


def main() -> None:
    rows, table = read_table(paths.DAILY_TABLE), price_table()
    seasons = all_seasons(rows)
    open_days = complete_open_days(seasons)
    signal = season_signal(open_days, range(FIRST_SIGNAL_YEAR, max(open_days) + 1))
    forecasts = {}
    for issue in ISSUE_DATES:
        past, _ = track_record(ice_inputs(rows, issue), open_days, max(open_days) + 1)
        ice = {p.year: float(round(p.ridge - p.trend)) for p in past}
        forecasts[issue.name] = ice
    result = {
        "through": max(open_days),
        "links": [link_json(r, table, signal, forecasts) for r in check_links(table, signal)],
        "described": described(table, signal),
        "opening": opening_test(rows, seasons),
    }
    paths.PRICE_TEST.write_text(json.dumps(result, indent=1) + "\n")
    for r in result["links"]:
        print({k: v for k, v in r.items() if k != "years"})
    print(json.dumps(result["described"], indent=1))
    print(json.dumps(result["opening"], indent=1))


if __name__ == "__main__":
    main()

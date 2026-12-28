"""Works out everything the page shows and writes it as one JSON file."""

import csv
import json
from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass
from datetime import date, timedelta
from itertools import groupby
from pathlib import Path

import numpy as np

from seaice import paths
from seaice.contract import DOLLARS_PER_DAY, STRIKE_DAYS, Price, payout, price, seasons_around
from seaice.daily import DayRow
from seaice.evaluate import PastForecast, Skill, measure_skill, past_forecasts
from seaice.forecast import (
    INPUT_SEAS,
    ISSUE_DATES,
    Inputs,
    IssueDate,
    distance_from_trend,
    ice_inputs,
    ridge_forecast,
    season_trend,
)
from seaice.ledger import SavedForecast
from seaice.opening import average_opening, opening_days
from seaice.route import smooth
from seaice.season import SEASON_END, SEASON_START, Season, season

TEST_LENGTH = 20  # seasons, counted back from the one being forecast
PROVISIONAL_FROM = (11, 15)  # the route has never been open this late
FIRST_OPENING_TEST = 2008
WORLD_SEA_CARGO_MILLION_TONS = 12_300  # 2025, UNCTAD Review of Maritime Transport 2026


@dataclass(frozen=True)
class Voyages:
    year: int
    crossings: int
    cargo_million_tons: float


def complete_open_days(seasons: Sequence[Season]) -> dict[int, float]:
    return {s.year: float(s.open_days) for s in seasons if s.complete}


def track_years(target: int) -> range:
    return range(target - TEST_LENGTH, target)


def track_record(
    inputs: Inputs, open_days: Mapping[int, float], target: int
) -> tuple[list[PastForecast], Skill]:
    past = past_forecasts(inputs, open_days, track_years(target))
    return past, measure_skill(past)


def burn_price(open_days: Mapping[int, float], target: int) -> Price:
    return price(np.array([open_days[y] for y in track_years(target)]))


def warming_price(open_days: Mapping[int, float], past: Sequence[PastForecast], target: int):
    trend = season_trend(open_days, target)
    return price(
        seasons_around(trend, np.array([p.actual for p in past]), np.array([p.trend for p in past]))
    )


def make_forecast(
    rows: Sequence[DayRow], open_days: Mapping[int, float], issue: IssueDate, today: date
) -> SavedForecast:
    """This year's forecast, ready to save. Uses only days up to the end of its window."""
    year = today.year
    start, end = issue.window(year)
    known = [r for r in rows if r.day <= end]
    past_days = {y: d for y, d in open_days.items() if y < year}
    inputs = ice_inputs(known, issue)
    if known[-1].day < end:
        raise ValueError(f"ice data does not reach {end} yet, so no forecast can be made")
    past, skill = track_record(inputs, past_days, year)
    trend, ridge = season_trend(past_days, year), ridge_forecast(inputs, past_days, year)
    has_inputs = year in inputs
    published = "ridge" if skill.ridge_is_better and has_inputs else "trend"
    distances = distance_from_trend(inputs, year) if has_inputs else ()
    actual = np.array([p.actual for p in past])
    around = np.array([getattr(p, published) for p in past])
    chosen = ridge if published == "ridge" else trend
    names = (*INPUT_SEAS, "last_september")
    return SavedForecast(
        year=year,
        issue=issue.name,
        due=issue.day(year).isoformat(),
        saved_on=today.isoformat(),
        trend=round(trend, 1),
        ridge=round(ridge, 1),
        published=published,
        price=price(seasons_around(chosen, actual, around)),
        inputs={
            f"{name}_vs_trend": round(value, 2)
            for name, value in zip(names, distances, strict=False)
        },
        inputs_final=all(r.final for r in known if start <= r.day <= end),
    )


def score(forecast: SavedForecast, rows: Sequence[DayRow]) -> dict | None:
    """How the season turned out. None until mid November."""
    if rows[-1].day < date(forecast.year, *PROVISIONAL_FROM):
        return None
    result = season(rows, forecast.year)
    last = next((r for r in rows if r.day == date(forecast.year, *SEASON_END)), None)
    return {
        "openDays": result.open_days,
        "miss": round(forecast.days - result.open_days, 1),
        "trendMiss": round(forecast.trend - result.open_days, 1),
        "payout": float(payout(result.open_days)),
        "final": last is not None and last.final,
    }


def open_spells(rows: Sequence[DayRow], year: int) -> list[list[str]]:
    """First and last day of each unbroken open spell, for the calendar chart."""
    start, end = date(year, *SEASON_START), date(year, *SEASON_END)
    days = [r for r in rows if start <= r.day <= end]
    flags = smooth(np.array([r.open for r in days], dtype=bool))
    spells = (
        [r.day for r, _ in group]
        for is_open, group in groupby(zip(days, flags, strict=True), key=lambda pair: pair[1])
        if is_open
    )
    return [[s[0].isoformat(), s[-1].isoformat()] for s in spells]


def read_voyages(path: Path) -> list[Voyages]:
    with path.open(newline="") as source:
        return [
            Voyages(int(r["year"]), int(r["voyages"]), float(r["cargo_million_tons"]))
            for r in csv.DictReader(source)
        ]


def opening_json(seasons: Sequence[Season], target: int) -> dict:
    """The usual opening date, and how far off that has been. Rules: docs/price-test.md."""
    openings = opening_days(s for s in seasons if s.year < target)
    tested = [y for y in openings if y >= FIRST_OPENING_TEST]
    misses = [abs(openings[y] - average_opening(openings, y)) for y in tested]
    day = date(target, *SEASON_START) + timedelta(days=round(average_opening(openings, target)))
    return {"day": day.isoformat(), "miss": round(float(np.mean(misses)), 1)}


def ships_json(voyages: Sequence[Voyages]) -> dict:
    latest = max(voyages, key=lambda v: v.year)
    return {
        "crossings": {str(v.year): v.crossings for v in voyages},
        "latest": latest.year,
        "cargoShare": latest.cargo_million_tons / WORLD_SEA_CARGO_MILLION_TONS,
    }


def price_test_json(result: dict) -> dict:
    keys = ("name", "first_year", "summers", "link", "luck_corrected", "needed", "found")
    return {
        "through": result["through"],
        "links": [
            {k: link[k] for k in keys}
            | {
                "forecast": link["forecast"],
                "forecastFound": link["forecast_found"],
                "smallestEffect": link["smallest_effect"],
                "changePer10Days": link["change_per_10_days"],
            }
            for link in result["links"]
        ],
    }


def site_data(
    rows: Sequence[DayRow],
    seasons: Sequence[Season],
    saved: Sequence[SavedForecast],
    luck: dict,
    price_test: dict,
    voyages: Sequence[Voyages],
) -> dict:
    open_days = complete_open_days(seasons)
    target = max(open_days) + 1
    tests = {i.name: track_record(ice_inputs(rows, i), open_days, target) for i in ISSUE_DATES}
    past = tests[ISSUE_DATES[0].name][0]
    return {
        "dataThrough": rows[-1].day.isoformat(),
        "contract": {"strikeDays": STRIKE_DAYS, "dollarsPerDay": DOLLARS_PER_DAY},
        "seasons": [
            {
                "year": s.year,
                "openDays": s.open_days,
                "complete": s.complete,
                "spells": open_spells(rows, s.year),
            }
            for s in seasons
        ],
        "next": {"year": target, "trend": round(season_trend(open_days, target), 1)},
        "opening": opening_json(seasons, target),
        "ships": ships_json(voyages),
        "priceTest": price_test_json(price_test),
        "prices": {
            "burn": asdict(burn_price(open_days, target)),
            "warming": asdict(warming_price(open_days, past, target)),
        },
        "tests": {name: _test_json(*test) for name, test in tests.items()},
        "luck": luck["checks"] if luck["target"] == target else {},
        "saved": [asdict(f) | {"days": f.days, "score": score(f, rows)} for f in saved],
    }


def _test_json(past: Sequence[PastForecast], skill: Skill) -> dict:
    return {
        "skill": asdict(skill) | {"ridgeIsBetter": skill.ridge_is_better},
        "years": [
            {
                "year": p.year,
                "actual": p.actual,
                "trend": round(p.trend, 1),
                "ridge": round(p.ridge, 1),
            }
            for p in past
        ],
    }


def write_site(data: dict, maps: dict) -> None:
    paths.SITE_DATA.mkdir(parents=True, exist_ok=True)
    for name, content in (("site", data), ("maps", maps)):
        text = json.dumps(content, separators=(",", ":"), allow_nan=False)
        (paths.SITE_DATA / f"{name}.json").write_text(text)

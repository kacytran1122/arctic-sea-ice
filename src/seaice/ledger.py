"""Saved forecasts. Each is written once and never edited."""

import json
from dataclasses import asdict, dataclass
from datetime import date
from pathlib import Path

from seaice.contract import Price
from seaice.forecast import ISSUE_DATES, IssueDate

# A missed run can still save its forecast until this day, using only the ice data it would have
# had on time. After that the route may already be open, so it would no longer be a forecast.
LAST_SAVE = (7, 31)
FIRST_FORECAST_YEAR = 2027


@dataclass(frozen=True)
class SavedForecast:
    year: int
    issue: str  # "june" or "july"
    due: str  # the day it was meant to be saved
    saved_on: str  # the day it was
    trend: float
    ridge: float
    published: str  # "ridge" or "trend", chosen by the rule in docs/method.md
    price: Price
    inputs: dict[str, float]
    inputs_final: bool  # False if any input day was still near-real-time data

    @property
    def days(self) -> float:
        return self.ridge if self.published == "ridge" else self.trend


def file_for(folder: Path, year: int, issue: str) -> Path:
    return folder / f"{year}-{issue}.json"


def due_now(folder: Path, today: date) -> list[IssueDate]:
    """Forecasts that should be saved today: due, not saved yet and not too late."""
    return [
        issue
        for issue in ISSUE_DATES
        if issue.day(today.year) <= today <= date(today.year, *LAST_SAVE)
        and not file_for(folder, today.year, issue.name).exists()
    ]


def missed(folder: Path, today: date) -> list[str]:
    """Forecasts of this year that were never saved and no longer can be."""
    if today <= date(today.year, *LAST_SAVE) or today.year < FIRST_FORECAST_YEAR:
        return []
    names = (i.name for i in ISSUE_DATES)
    return [n for n in names if not file_for(folder, today.year, n).exists()]


def save(folder: Path, forecast: SavedForecast) -> Path:
    path = file_for(folder, forecast.year, forecast.issue)
    folder.mkdir(parents=True, exist_ok=True)
    with path.open("x") as out:  # "x" refuses to overwrite
        json.dump(asdict(forecast), out, indent=2)
        out.write("\n")
    return path


def load_all(folder: Path) -> list[SavedForecast]:
    order = [i.name for i in ISSUE_DATES]
    saved = [_load(path) for path in folder.glob("*.json")]
    return sorted(saved, key=lambda f: (f.year, order.index(f.issue)))


def _load(path: Path) -> SavedForecast:
    raw = json.loads(path.read_text())
    return SavedForecast(**{**raw, "price": Price(**raw["price"])})

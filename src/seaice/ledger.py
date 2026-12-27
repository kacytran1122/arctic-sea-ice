"""Saved forecasts. Each is written once and never edited."""

import json
from dataclasses import asdict, dataclass
from datetime import date, timedelta
from pathlib import Path

from seaice.contract import Price
from seaice.forecast import ISSUE_DATES, IssueDate

GRACE_DAYS = 7  # how late a missed run may still save. The inputs are the same either way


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
    """Forecasts that should be saved today: due within the last week and not saved yet."""
    return [
        issue
        for issue in ISSUE_DATES
        if issue.day(today.year) <= today <= issue.day(today.year) + timedelta(days=GRACE_DAYS)
        and not file_for(folder, today.year, issue.name).exists()
    ]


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

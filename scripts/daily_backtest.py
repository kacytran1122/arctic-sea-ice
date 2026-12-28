"""Reproduce docs/daily-backtest.md with uv run python scripts/daily_backtest.py."""

import json
from dataclasses import asdict, dataclass
from datetime import date, timedelta

from seaice import paths
from seaice.daily import read_table
from seaice.outlook import LEADS, estimate, observed

FIRST = date(2006, 1, 1)
END = date(2026, 1, 1)
OUTPUT = paths.SITE_DATA.parent / "daily-backtest.json"


@dataclass
class Counts:
    days: int = 0
    n: int = 0
    opens: int = 0
    hits: int = 0
    falseOpens: int = 0
    repeatErrors: int = 0
    squaredError: float = 0

    def add(self, p, actual, repeat):
        self.n += 1
        self.opens += actual
        self.hits += actual and p >= 0.5
        self.falseOpens += not actual and p >= 0.5
        self.repeatErrors += repeat != actual
        self.squaredError += (p - actual) ** 2


def replay(rows, first=FIRST, end=END):
    valid = {r.day: r for r in rows if r.final and observed(r)}
    available = iter(sorted(valid))
    next_day = next(available, None)
    history = {}
    result = {}
    for i in range((end - first).days + max(LEADS)):
        issued = first + timedelta(days=i - max(LEADS))
        while next_day is not None and next_day <= issued - timedelta(days=8):
            history[next_day] = valid[next_day].open
            next_day = next(available, None)
        latest = valid.get(issued - timedelta(days=2))
        for lead in LEADS:
            target = issued + timedelta(days=lead)
            if not first <= target < end:
                continue
            year = result.setdefault(target.year, {"year": {}, "season": {}})
            groups = [year["year"].setdefault(lead, Counts())]
            if 6 <= target.month <= 11:
                groups.append(year["season"].setdefault(lead, Counts()))
            for g in groups:
                g.days += 1
            if latest is None or target not in valid:
                continue
            try:
                p = estimate(history, latest, issued, lead)["p"]
            except ValueError as exc:
                if "Too few observations" not in str(exc):
                    raise
                continue
            for g in groups:
                g.add(p, valid[target].open, latest.open)
    return result


if __name__ == "__main__":
    results = replay(read_table(paths.DAILY_TABLE))
    OUTPUT.write_text(json.dumps(results, default=asdict, indent=1, allow_nan=False) + "\n")
    for group in ("year", "season"):
        for h in LEADS:
            items = [y[group][h] for y in results.values()]
            c = Counts(**{k: sum(getattr(x, k) for x in items) for k in asdict(Counts())})
            print(
                group,
                h,
                c,
                "accuracy",
                1 - (c.opens - c.hits + c.falseOpens) / c.n,
                "repeat",
                1 - c.repeatErrors / c.n,
                "open recall",
                c.hits / c.opens,
                "Brier",
                c.squaredError / c.n,
                c.repeatErrors / c.n,
            )

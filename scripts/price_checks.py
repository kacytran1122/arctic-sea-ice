"""Extra checks on the price and opening results, run after the main test. They decide nothing.

Run: uv run python scripts/price_checks.py
"""

import json

import numpy as np

from seaice import paths
from seaice.daily import read_table
from seaice.evaluate import PastForecast, measure_skill
from seaice.forecast import FIRST_TRAINING_YEAR, IssueDate, distance_from_trend, ice_inputs
from seaice.opening import average_opening, opening_days, ridge_opening
from seaice.price_links import luck, rank_link, season_signal, summer_change
from seaice.prices import read_prices
from seaice.publish import complete_open_days, read_voyages
from seaice.season import all_seasons

FREIGHT = "sea_freight"
MAY = 5
AUGUST = IssueDate("august", 8, (7, 15), (7, 24))
OPEN_BY_JULY_24 = 53  # days after June 1


def show(name: str, ice: np.ndarray, change: np.ndarray, direction: int = -1) -> None:
    link, chance = rank_link(ice, change, direction), luck(ice, change, direction)
    print(f"{name:<45} link {link:5.2f}   luck {100 * chance:5.1f}%")


def freight_checks(rows, table) -> None:
    result = json.loads(paths.PRICE_TEST.read_text())
    summers = next(p for p in result["links"] if p["name"] == FREIGHT)["years"]
    years = [s["year"] for s in summers]
    ice = np.array([s["signal"] for s in summers])
    change = np.array([s["change"] for s in summers])
    show("All summers", ice, change)
    for gap in ((2020, 2021), (2021, 2022), (2021, 2022, 2023, 2024)):
        keep = [i for i, y in enumerate(years) if y not in gap]
        show(f"Without {gap[0]} to {gap[-1]}", ice[keep], change[keep])
    show("First 8 summers", ice[:8], change[:8])
    show("Last 9 summers", ice[8:], change[8:])
    for base in (4, 6, 7):
        moved = np.array([summer_change(table, FREIGHT, y, base) for y in years])
        show(f"Change measured from month {base}", ice, moved)

    crossings = np.array([v.crossings for v in read_voyages(paths.VOYAGES) if v.year in years])
    show("Yearly change in crossings against freight", np.diff(crossings), change[1:])
    open_days = complete_open_days(all_seasons(rows))
    before = season_signal(open_days, range(1995, 2010))
    earlier = np.array([summer_change(table, FREIGHT, y, MAY) for y in before])
    show("1995 to 2009, before ships used the route", np.array(list(before.values())), earlier)


def august_opening(rows) -> None:
    openings = opening_days(all_seasons(rows))
    openings = {y: d for y, d in openings.items() if d > OPEN_BY_JULY_24}
    inputs = ice_inputs(rows, AUGUST)
    distances = {y: distance_from_trend(inputs, y) for y in inputs if y >= FIRST_TRAINING_YEAR}
    skill = measure_skill(
        [
            PastForecast(y, d, average_opening(openings, y), ridge_opening(distances, openings, y))
            for y, d in openings.items()
            if y >= 2008
        ]
    )
    print(
        f"August 1 opening date: ice {skill.ridge_miss:.1f} days off, "
        f"plain average {skill.trend_miss:.1f}, over {skill.years} summers"
    )


def main() -> None:
    rows = read_table(paths.DAILY_TABLE)
    freight_checks(rows, read_prices(paths.PRICES))
    august_opening(rows)


if __name__ == "__main__":
    main()

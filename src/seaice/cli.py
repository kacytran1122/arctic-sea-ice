"""Commands. `seaice weekly` is what GitHub runs; the others are its parts."""

import argparse
import json
from datetime import UTC, date, datetime

from seaice import map_store, outlook, paths, simulation
from seaice.build import build_history, update
from seaice.daily import read_table, write_table
from seaice.ledger import due_now, load_all, missed, save
from seaice.publish import (
    complete_open_days,
    make_forecast,
    read_voyages,
    site_data,
    write_site,
)
from seaice.season import all_seasons

RECENT_DAYS = 14


def cmd_build() -> None:
    table = build_history()
    maps = map_store.build_maps(all_seasons(table)[-1].year)
    map_store.store(maps, paths.MAPS)
    print(f"{len(table)} days, {table[0].day} to {table[-1].day}")


def cmd_update(today: date) -> None:
    before = read_table(paths.DAILY_TABLE)[-1].day
    table, files = update(today)
    year = table[-1].day.year
    if not files:
        raise RuntimeError(f"NSIDC lists no ice files for {year}. Has the data moved?")
    blank = [r.day for r in table[-RECENT_DAYS:] if r.kara is None]
    if blank:
        print(f"::warning::{len(blank)} days without ice data lately, first {blank[0]}")
    maps = map_store.refresh(map_store.load(paths.MAPS), files)
    if maps["latest"]["day"] != str(table[-1].day):
        raise ValueError("Satellite listing does not cover the latest observation")
    write_table(table, paths.DAILY_TABLE)
    map_store.store(maps, paths.MAPS)
    print(f"data was through {before}, now through {table[-1].day}")


def cmd_forecast(today: date) -> None:
    """Save any forecast that is due. Does nothing on most days."""
    for name in missed(paths.FORECASTS, today):
        print(f"::warning::the {name} forecast for {today.year} was never saved")
    due = due_now(paths.FORECASTS, today)
    if not due:
        print("no forecast due")
        return
    rows = read_table(paths.DAILY_TABLE)
    open_days = complete_open_days(all_seasons(rows))
    for issue in due:
        path = save(paths.FORECASTS, make_forecast(rows, open_days, issue, today))
        print(f"saved {path.name}")


def cmd_site() -> None:
    rows = read_table(paths.DAILY_TABLE)
    luck = json.loads(paths.LUCK_CHECK.read_text())
    price_test = json.loads(paths.PRICE_TEST.read_text())
    voyages = read_voyages(paths.VOYAGES)
    data = site_data(rows, all_seasons(rows), load_all(paths.FORECASTS), luck, price_test, voyages)
    maps = map_store.load(paths.MAPS)
    observations = outlook.dashboard(rows)
    if not (maps["latest"]["day"] == data["dataThrough"] == observations["ice"][-1]["day"]):
        raise ValueError("Refusing to publish mismatched Arctic dates")
    write_site(data, maps)
    (paths.SITE_DATA / "observatory.json").write_text(
        json.dumps(observations, allow_nan=False, separators=(",", ":"))
    )
    (paths.SITE_DATA / "arctic.json").write_text(
        json.dumps(
            dict(site=data, maps=maps, observatory=observations),
            allow_nan=False,
            separators=(",", ":"),
        )
    )
    simulation.publish()
    (paths.SITE_DATA / "gas-spread.json").write_bytes(
        (paths.ROOT / "data/observatory/gas-spread.json").read_bytes()
    )
    (paths.SITE_DATA / "daily-ttf.json").write_bytes(
        (paths.ROOT / "data/observatory/daily-ttf.json").read_bytes()
    )
    (paths.SITE_DATA / "gaspulse.json").write_bytes(
        (paths.ROOT / "data/observatory/gaspulse.json").read_bytes()
    )
    print(f"wrote {paths.SITE_DATA}")


def cmd_weekly(today: date) -> None:
    cmd_update(today)
    cmd_forecast(today)
    cmd_site()


def main() -> None:
    parser = argparse.ArgumentParser(prog="seaice", description=__doc__)
    parser.add_argument("command", choices=["build", "update", "forecast", "site", "weekly"])
    command = parser.parse_args().command
    today = datetime.now(UTC).date()
    actions = {
        "build": cmd_build,
        "update": lambda: cmd_update(today),
        "forecast": lambda: cmd_forecast(today),
        "site": cmd_site,
        "weekly": lambda: cmd_weekly(today),
    }
    actions[command]()

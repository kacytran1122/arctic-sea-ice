"""Keeps one September 15 map per year, plus the latest day, in data/maps.json."""

import json
from dataclasses import asdict
from datetime import date
from pathlib import Path

from seaice import paths
from seaice.download import FINAL_YEARLY_URL, DailyFile, fetch, list_yearly_files
from seaice.grid import Grid, load_grid
from seaice.maps import MAP_DAY, IceMap, map_from_file
from seaice.season import FIRST_YEAR


def to_json(ice_map: IceMap) -> dict:
    return asdict(ice_map) | {"day": ice_map.day.isoformat()}


def load(path: Path) -> dict:
    return json.loads(path.read_text())


def store(maps: dict, path: Path) -> None:
    path.write_text(json.dumps(maps, separators=(",", ":")) + "\n")


def build_maps(last_year: int) -> dict:
    """Every year's map, from the yearly files. Needed once."""
    grid, names = load_grid(paths.GRID), list_yearly_files()
    years = {}
    for year in range(FIRST_YEAR, last_year + 1):
        file = fetch(f"{FINAL_YEARLY_URL}/{names[year]}", paths.YEARLY / names[year])
        years[str(year)] = to_json(map_from_file(file, date(year, *MAP_DAY), grid))
    return {"rows": len(grid.y_km), "columns": len(grid.x_km), "years": years, "latest": None}


def refresh(maps: dict, files: list[DailyFile]) -> dict:
    """Add this year's September 15 once it exists, and replace the latest day."""
    grid = load_grid(paths.GRID)
    by_day = {f.day: f for f in files}
    latest = by_day[max(by_day)]
    wanted = [
        by_day[day]
        for year in {f.day.year for f in files}
        if (day := date(year, *MAP_DAY)) in by_day and str(year) not in maps["years"]
    ]
    added = {str(f.day.year): _map_of(f, grid) for f in wanted}
    return {**maps, "years": {**maps["years"], **added}, "latest": _map_of(latest, grid)}


def _map_of(file: DailyFile, grid: Grid) -> dict:
    path = fetch(file.url, paths.DAILY / file.url.rsplit("/", 1)[1])
    return to_json(map_from_file(path, file.day, grid))

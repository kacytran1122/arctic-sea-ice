"""Monthly gas, freight and oil prices from the St. Louis Fed (FRED). Free, no sign-in."""

import csv
import io
import urllib.request
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

FRED_URL = "https://fred.stlouisfed.org/graph/fredgraph.csv?id="
TIMEOUT_SECONDS = 60

Months = dict[str, float]  # "2026-08" to a price
PriceTable = dict[str, Months]  # month to the prices known for it


@dataclass(frozen=True)
class Series:
    name: str
    fred_id: str


SERIES = (
    Series("gas_europe", "PNGASEUUSDM"),
    Series("gas_asia", "PNGASJPUSDM"),
    Series("gas_us", "PNGASUSUSDM"),
    Series("bulk_freight", "IGREA"),
    Series("sea_freight", "PCU483111483111"),
    Series("oil", "POILBREUSDM"),
)


def parse_fred(text: str, fred_id: str) -> Months:
    """Months that have a value. FRED writes a missing one as a dot or a blank."""
    rows = csv.reader(io.StringIO(text))
    if next(rows, None) != ["observation_date", fred_id]:
        raise ValueError(f"FRED did not send the series {fred_id}")
    return {day[:7]: float(value) for day, value in rows if value not in ("", ".")}


def _read(fred_id: str) -> str:
    with urllib.request.urlopen(f"{FRED_URL}{fred_id}", timeout=TIMEOUT_SECONDS) as reply:
        return reply.read().decode("utf-8")


def merge(by_name: Mapping[str, Months]) -> PriceTable:
    months = sorted({month for series in by_name.values() for month in series})
    return {
        month: {name: series[month] for name, series in by_name.items() if month in series}
        for month in months
    }


def download_prices() -> PriceTable:
    return merge({s.name: parse_fred(_read(s.fred_id), s.fred_id) for s in SERIES})


def write_prices(path: Path, table: PriceTable) -> None:
    names = [s.name for s in SERIES]
    with path.open("w", newline="") as out:
        writer = csv.DictWriter(out, ["month", *names], lineterminator="\n")
        writer.writeheader()
        writer.writerows({"month": month, **known} for month, known in table.items())


def read_prices(path: Path) -> PriceTable:
    with path.open(newline="") as source:
        return {
            row["month"]: {k: float(v) for k, v in row.items() if k != "month" and v}
            for row in csv.DictReader(source)
        }

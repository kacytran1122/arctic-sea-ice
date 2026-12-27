"""Where things live in the project folder."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
GRID = RAW / "ancillary" / "G02202-ancillary-psn25-v06r00.nc"
YEARLY = RAW / "cdr"
DAILY = RAW / "daily"
DAILY_TABLE = ROOT / "data" / "daily.csv"
FORECASTS = ROOT / "forecasts"
SITE_DATA = ROOT / "web" / "public" / "data"

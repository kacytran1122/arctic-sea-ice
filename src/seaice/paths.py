"""Where things live in the project folder."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
GRID = RAW / "ancillary" / "G02202-ancillary-psn25-v06r00.nc"
YEARLY = RAW / "cdr"
DAILY = RAW / "daily"
DAILY_TABLE = ROOT / "data" / "daily.csv"
LUCK_CHECK = ROOT / "data" / "luck_check.json"
MAPS = ROOT / "data" / "maps.json"
FORECASTS = ROOT / "forecasts"
SITE_DATA = ROOT / "web" / "public" / "data"
PRICES = ROOT / "data" / "prices.csv"
PRICE_TEST = ROOT / "data" / "price_test.json"
VOYAGES = ROOT / "data" / "voyages.csv"

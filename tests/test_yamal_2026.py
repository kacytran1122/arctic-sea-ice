import csv
import json
from pathlib import Path
from runpy import run_path

ROOT = Path(__file__).resolve().parents[1]


def test_no_inferred_delays():
    audit = run_path(str(ROOT / "scripts/yamal_2026.py"))["audit"]
    state = {
        "events": {"1234567": {"2026-06-04T00:00:00+00:00 out yamal-lng": "SHIP"}},
        "estimates": {},
    }
    rows = audit(state, [{"ships": ["Ship"]}], {})
    assert rows[0]["leads"] and rows[0]["late"] is None and not rows[0]["inSeason"]


def test_gas_display():
    with (ROOT / "data/prices.csv").open() as f:
        prices = {r["month"]: float(r["gas_europe"]) for r in csv.DictReader(f) if r["gas_europe"]}
    pairs = json.loads((ROOT / "web/src/gasPrices.json").read_text())
    for file in ("gas-models", "gas-blends"):
        report = json.loads((ROOT / f"web/public/{file}.json").read_text())
        assert list(pairs) == report["months"]
        assert [b > a for a, b in pairs.values()] == report["actual"]
        for month, (a, b) in pairs.items():
            assert b == prices[month] and a == prices[month[:5] + f"{int(month[5:]) - 1:02}"]

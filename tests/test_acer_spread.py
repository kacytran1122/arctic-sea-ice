import json
from decimal import Decimal
from pathlib import Path
from runpy import run_path

import pytest

ROOT = Path(__file__).resolve().parents[1]
study = run_path(str(ROOT / "scripts/acer_spread.py"))


def test_complete_matched_months():
    headers = "".join(f"<th>{s} price, EUR/MWh</th>" for s in ("TTF", "HH", "JKM"))
    rows = [
        "<tr>"
        + "".join(f'<td data-order="{x}"></td>' for x in (m + "-01", "10.1", "99", "9.7"))
        + "</tr>"
        for m in study["months"]
    ]
    html = headers + "".join(rows)
    assert study["parse"](html) == dict.fromkeys(study["months"], Decimal("-0.4"))
    for invalid in [html + rows[0], html.replace(rows[1], ""), html.replace("EUR", "USD")]:
        with pytest.raises(ValueError):
            study["parse"](invalid)


def test_prior_only_and_tie():
    s = dict.fromkeys(study["months"], Decimal(1))
    s["2019-08"] = Decimal(2)
    rows = study["run"](s, dict.fromkeys(s, 0))["rows"]
    assert rows[0]["base"] and rows[0]["ice"] and not rows[0]["actual"]
    assert not rows[3]["base"] and not rows[3]["ice"]


def test_published_calls():
    data = json.loads((ROOT / "web/data/acer-spread.json").read_text())
    ice = json.loads((ROOT / "data/gas-ice.json").read_text())
    assert study["run"]({m: Decimal(str(v)) for m, v in data["spread"].items()}, ice) == data
    assert len(data["rows"]) == 18
    assert (data["hits"], data["base"], data["wins"], data["losses"], data["p"]) == (7, 9, 4, 6, 1)

import json
from runpy import run_path

import pytest

from seaice.paths import ROOT

module = run_path(str(ROOT / "scripts/observed_flows.py"))


def test_replay():
    panel = json.loads((ROOT / "data/observed-flows.json").read_text())
    result = module["replay"](panel)
    assert result == json.loads((ROOT / "web/public/observed.json").read_text())
    assert result["correct"] == [9, 10, 9, 10]
    assert result["mechanism"] == 1
    assert result["days"] == 492 and result["arrivals"] == 258
    assert [r["month"] for r in result["rows"] if r["calls"][2] != r["calls"][3]] == ["2024-09"]
    assert all(r["calls"][:2] == r["calls"][2:] for r in result["rows"])
    panel["2021-08"]["flow"] = 0
    assert module["replay"](panel)["rows"][:2] == result["rows"][:2]


def test_invalid_flows():
    values = dict.fromkeys(module["SOURCES"], 10)
    values.update(Total=65, LNG=5)
    row = dict(date="2021-05-01", values=values)
    with pytest.raises(ValueError):
        module["aggregate"]([row, row], [])
    values["Total"] = 70
    with pytest.raises(ValueError):
        module["aggregate"]([row], [])

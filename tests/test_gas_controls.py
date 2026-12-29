import json
from pathlib import Path
from runpy import run_path

import pytest

ROOT = Path(__file__).resolve().parents[1]
study = run_path(str(ROOT / "scripts/gas_controls.py"))
controls = json.loads((ROOT / "data/gas-controls.json").read_text())
report = json.loads((ROOT / "web/data/gas-controls.json").read_text())
series = json.loads((ROOT / "web/data/monthly-chain.json").read_text())["months"]
signals = json.loads((ROOT / "data/gas-ice.json").read_text())


def test_control_coverage():
    assert list(controls) == study["study"]["MONTHS"][12:-1]
    assert sum(r["stockRebuilt"] for r in controls.values()) == 14
    assert sum(r["pipelineRebuilt"] for r in controls.values()) == 13
    assert all(r["stocks"] > 0 and r["pipeline"] > 0 for r in controls.values())


def test_published_imports_and_crisis_exclusion():
    panel = [dict(r, ttf=r["spread"]) for r in series]
    result = study["run"](panel, controls, signals)
    for key, n in [("full", 71), ("outside", 58)]:
        assert result[key]["n"] == n
        assert result[key]["imports"] == pytest.approx(report[key]["imports"], abs=1e-4)
        for field in ("imports", "ttf"):
            _, lo, hi = report[key][field]
            assert lo < 0 < hi


def test_future_outcome_cannot_change_calls():
    panel = [dict(r, ttf=r["spread"]) for r in series]
    before = study["run"](panel, controls, signals)["forecast"]
    panel[-1]["ttf"] += 10000
    after = study["run"](panel, controls, signals)["forecast"]
    assert len(before["calls"]) == 36
    for key in ("base", "ice"):
        assert [c[key] for c in before["calls"]] == [c[key] for c in after["calls"]]
    assert before["mae"] != after["mae"]


def test_forecast_tie():
    f = report["forecast"]
    assert f["gains"] == [0, 0, 0] and f["p"] == 1
    assert len(f["calls"]) == 36
    assert all(r["ice"] == r["base"] for r in f["calls"])
    assert sum(r["ice"] == r["up"] for r in f["calls"]) == 16

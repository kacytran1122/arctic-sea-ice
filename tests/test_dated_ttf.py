import json
from copy import deepcopy
from pathlib import Path
from runpy import run_path

ROOT = Path(__file__).resolve().parents[1]
s = run_path(str(ROOT / "scripts/dated_ttf.py"))
data = json.loads((ROOT / "data/ttf-releases.json").read_text())
result = json.loads((ROOT / "web/data/dated-ttf.json").read_text())


def test_dated_ledger():
    assert s["run"](data) == result
    assert (result["n"], result["base"], result["ice"], result["wins"], result["losses"]) == (
        106,
        59,
        53,
        1,
        7,
    )
    assert len(result["rows"]) == 132
    for r in result["rows"]:
        if "gap" in r:
            continue
        assert max(r[k] for k in ["priceDate", "iceDate", "through"]) <= r["cutoff"] < r["known"]
        assert r["iceMonth"] == s["shift"](r["target"], -2)
        assert r["priceMonth"] in [s["shift"](r["target"], i) for i in (-2, -3)]


def test_unreleased_prices_cannot_change_forecast():
    changed = deepcopy(data)
    for key in ("2019-12", "2020-01", "2020-02"):
        changed["ttf"][key]["value"] = 10000
    for key in ("2019-12", "2020-01"):
        changed["ice"][key]["value"] = 1
    r = s["run"](changed)["rows"][60]
    baseline = result["rows"][60]
    assert r["target"] == "2020-01" and r["cutoff"] == "2019-12-31"
    assert [r[k] for k in ("base", "ice", "n")] == [baseline[k] for k in ("base", "ice", "n")]


def test_late_report_and_leap_year():
    changed = deepcopy(data)
    r = s["prepare"](data, "2020-03")
    assert r["cutoff"] == "2020-02-29"
    changed["ice"]["2020-01"]["date"] = "2020-03-01"
    assert "gap" in s["prepare"](changed, "2020-03")
    assert "gap" in s["prepare"](data, "2016-06")

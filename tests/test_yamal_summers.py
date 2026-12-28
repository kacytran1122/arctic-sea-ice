from runpy import run_path

import pytest

from seaice.paths import ROOT

study = run_path(str(ROOT / "scripts/yamal_summers.py"))


def test_summers():
    panel = study["read"](study["PANEL"])
    out = study["replay"](panel)
    assert out == study["read"](ROOT / "web/public/yamal-summers.json")
    corridor, eu = out
    assert corridor["hits"] == [14, 8, 13, 14]
    assert eu["hits"] == [14, 11, 13, 13]
    assert len(corridor["rows"]) == 27 and len(eu["rows"]) == 21
    assert [r["adjusted"] for r in out] == [0.125, 0.25]
    assert eu["rows"][3]["month"] == "2021-08"
    assert corridor["rows"][-1]["cargo"] == [8, 8]
    assert corridor["rows"][-3]["cargo"] == [0, 2]
    panel["2026-08"]["cargo"] = 99
    assert study["replay"](panel)[0]["rows"][:-1] == corridor["rows"][:-1]
    del panel["2019-06"]
    with pytest.raises(KeyError):
        study["replay"](panel)

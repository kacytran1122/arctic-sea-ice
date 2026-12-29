import json
from pathlib import Path
from runpy import run_path

import pytest

ROOT = Path(__file__).resolve().parents[1]
study = run_path(str(ROOT / "scripts/yamal_lags.py"))
months = json.loads((ROOT / "web/data/monthly-chain.json").read_text())["months"]
results = json.loads((ROOT / "web/data/yamal-lags.json").read_text())


@pytest.mark.parametrize("h", [1, 2, 3])
def test_pairing(h):
    panel = [dict(r, ttf=i * i) for i, r in enumerate(months)]
    rows = study["paired"](panel, h, False)
    assert len(rows) == 72 - h
    assert rows[-1]["ttf"] == 83**2 - (83 - h) ** 2
    assert rows[11]["month"] == "2020-12"
    assert rows[11]["ttf"] == (23 + h) ** 2 - 23**2
    assert rows[11]["total"] == months[23]["total"]
    assert rows[11]["asia"] == months[23]["asia"]
    volume = study["paired"](panel, h, True)
    assert len(volume) == 60 and volume[-1]["month"] == "2024-12"
    assert volume[-1]["ttf"] == (71 + h) ** 2 - 71**2
    with pytest.raises(ValueError):
        study["paired"](panel[1:], h, False)


def test_published_intervals():
    panel = [dict(r, ttf=r["imports"]) for r in months]
    rebuilt = study["run"](panel)
    for key, rows in results.items():
        for i, r in enumerate(rows):
            assert not r["supported"]
            for outcome in ("imports", "ttf"):
                a = r[outcome]
                assert a["low"] < a["lo"] < a["mid"] < a["hi"] < a["high"]
                assert a["lo"] < 0 < a["hi"]
            assert rebuilt[key][i]["imports"] == pytest.approx(r["imports"], abs=0.0001)

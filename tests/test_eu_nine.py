from itertools import product
from runpy import run_path

import pytest

from seaice.paths import ROOT

study = run_path(str(ROOT / "scripts/eu_nine.py"))


def test_paired_nine():
    result = study["run"]()
    assert result == study["read"](ROOT / "web/public/eu-nine.json")
    assert result["hits"] == [14, 12, 14, 16]
    assert result["rises"] == 19 and result["iceChanges"] == 6
    deltas = []
    for year in range(2018, 2027):
        rows = [r for r in result["rows"] if r["month"].startswith(str(year))]
        assert len(rows) == 3
        deltas.append(
            sum(int(r["calls"][3] == r["up"]) - int(r["calls"][0] == r["up"]) for r in rows)
        )
    assert deltas[1:3] == [0, 3] and sum(deltas) == 2
    swaps = [
        sum(d * s for d, s in zip(deltas, signs, strict=True))
        for signs in product([-1, 1], repeat=9)
    ]
    assert result["p"] == sum(v >= 2 for v in swaps) / 512


def test_fail_closed():
    panel = study["read"](study["PANEL"])
    assert len(study["rates"](panel)) == 8
    del panel["2019-05"]["volumes"]["NO"]
    with pytest.raises(ValueError):
        study["rates"](panel)
    del panel["2019-05"]
    with pytest.raises(ValueError):
        study["rates"](panel)

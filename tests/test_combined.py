import json
import runpy

import numpy as np

from seaice import paths

study = runpy.run_path(str(paths.ROOT / "scripts/combined.py"))


def test_windows_and_blend_ties():
    values = np.array([[True]] + [[False]] * 6)
    assert study["season"](values, 1)[-1, 0] == -4 / 6
    assert study["season"](values, 5)[-1, 0] == -1
    assert study["season"](values, 1)[0, 0] == 1
    assert study["blend"](
        np.array([0.2, -0.2, 0, 0.2]), np.array([-0.2, 0.2, 0.1, -0.3])
    ).tolist() == [True, False, True, False]


def test_frozen_results_and_matched_benchmarks():
    public = study["PUBLIC"]
    rows = study["replay"]()
    assert rows == json.loads((public / "combined.json").read_text())
    assert len({(r["market"], r["lead"], r["model"]) for r in rows}) == 96
    base = {
        r["market"]: r["calendar"]
        for r in json.loads((public / "monthly-signal.json").read_text())["results"]
    }
    base.update(share=9, departures=12, charters=9)
    for r in rows:
        assert r["calendar"] == base[r["market"]]
        assert r["wins"] - r["losses"] == r["hits"] - r["calendar"] == sum(r["halves"])
        assert r["adjusted"] >= r["p"]

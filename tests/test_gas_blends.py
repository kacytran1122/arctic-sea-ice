import json
import runpy

import numpy as np

from seaice import paths

study = runpy.run_path(str(paths.ROOT / "scripts/gas_blends.py"))


def test_only_narrow_majority_can_change():
    rises = np.arange(6)
    assert study["vote"](rises, [True] * 6).tolist() == [False, False, True, True, True, True]
    assert study["vote"](rises, [False] * 6).tolist() == [False, False, False, False, True, True]


def test_frozen_and_paired():
    d = study["replay"]()
    assert d == json.loads((study["PUBLIC"] / "gas-blends.json").read_text())
    assert d["baseline"] == 45
    assert [(r["plain"]["hits"], r["ice"]["hits"]) for r in d["results"]] == [
        (45, 47),
        (52, 51),
        (49, 49),
    ]
    for r in d["results"]:
        for k in ("plain", "ice"):
            c = r[k]["vsCalendar"]
            assert c["wins"] - c["losses"] == r[k]["hits"] - 45
            assert not r[k]["beatsCalendar"]
        assert not r["passes"]

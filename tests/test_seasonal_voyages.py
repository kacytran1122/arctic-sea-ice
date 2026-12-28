import json
import runpy

import numpy as np

from seaice import paths

study = runpy.run_path(str(paths.ROOT / "scripts/seasonal_voyages.py"))


def test_same_month_past_only_and_tie():
    actual = np.array([[True, False, True], [False, True, True], [True, False, False]])
    assert study["calendar"](actual).tolist() == [[True, False, True], [False, False, True]]
    assert study["calendar"](actual, True)[0].tolist() == [False, False, False]
    assert len(set(map(tuple, study["ORDERS"]))) == 120


def test_scores_and_permutations():
    report = study["replay"]()
    assert report == json.loads((study["PUBLIC"] / "seasonal-voyages.json").read_text())
    share = report["panels"]["share"]
    assert (share["hits"], share["heldOutHits"]) == (9, 13)
    assert report["panels"]["departures"]["hits"] == 12
    assert report["targets"][0] == "2021-08"
    assert [r["hits"] for r in share["results"]] == [10, 9, 10, 8, 10, 9, 10, 7]
    for panel in report["panels"].values():
        for r in panel["results"]:
            assert r["wins"] - r["losses"] == r["gain"] == sum(r["correct"]) - panel["hits"]
            assert not r["flag"]
    assert share["results"][0]["asGood"] == 24

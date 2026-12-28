import json
import runpy

import pytest

from seaice import paths

study = runpy.run_path(str(paths.ROOT / "scripts/vessels.py"))


def test_aggregation():
    rows = [
        dict(
            from_terminal="Yamal LNG Terminal",
            voyage="export",
            IMO="1",
            start_date=m + "-01",
            to_country="Japan",
        )
        for m in study["MONTHS"]
    ]
    panel = study["aggregate"]([*rows, dict(rows[0], IMO="2", to_country="France")])
    assert panel["2020-07"] == dict(total=2, asia=1)
    with pytest.raises(ValueError):
        study["aggregate"](rows[:-1])
    with pytest.raises(ValueError):
        study["aggregate"]([*rows, rows[0]])


def test_vessels_report():
    monthly = json.loads(study["INPUT"].read_text())
    report = study["replay"](monthly)
    assert report == json.loads((study["PUBLIC"] / "vessels.json").read_text())
    assert len(report["results"]) == 16
    for r in report["results"]:
        if r["measure"] == "departures":
            actual = [False, True, True] * 5
            assert r["p"] == 1
        else:
            actual = [
                True,
                True,
                False,
                False,
                False,
                False,
                False,
                True,
                False,
                False,
                True,
                False,
                False,
                True,
                False,
            ]
        assert r["correct"] == [a == b for a, b in zip(actual, r["calls"], strict=True)]
        assert sum(r["annual"]) == r["hits"] == sum(r["correct"])
        assert not r["flag"]

import json
from datetime import UTC, date, datetime
from runpy import run_path

import numpy as np

from seaice import live_gas as g
from seaice.paths import ROOT


def test_next_day(tmp_path):
    now = datetime(2026, 12, 28, 12, tzinfo=UTC)
    g.write_once(
        tmp_path / "trend/2026-12-28.json",
        dict(
            issued=now.isoformat(),
            input="2026-12-26",
            forecasts=[dict(lead=1, target="2026-12-29", fallback=False, p=0)],
        ),
    )
    q = {date(y, 12, 24): 65 for y in range(2022, 2027)}
    q.update({date(y, 12, 29): 60 for y in range(2022, 2026)})
    g.issue(now, q, {}, tmp_path, lead=1)
    day = tmp_path / "gas/day"
    assert not (tmp_path / "gas/week").exists()
    assert not g.track(now, q, {}, day)["score"]["n"]
    q[date(2026, 12, 29)] = 63
    result = g.track(datetime(2026, 12, 30, tzinfo=UTC), q, {}, day)
    assert result["score"] == dict(n=1, ice=1, calendar=1, different=0)


def test_network():
    replay = run_path(str(ROOT / "scripts/network_test.py"))["replay"]()
    assert replay == g.read(ROOT / "web/public/network.json")
    drawing = json.loads((ROOT / "web/public/pipes.json").read_text())
    assert len(drawing["lines"]) == replay["pipes"] == 6323
    assert len(drawing["flow"]) == len(replay["backup"]) == 13
    for i, b in enumerate(replay["backup"]):
        assert 0 <= b <= i
    inputs = g.read(ROOT / "data/network-ice.json")
    for row in inputs["rows"]:
        x = (np.array(row["ice"]) - inputs["mean"]) / inputs["scale"]
        assert np.isclose(row["p"], 1 / (1 + np.exp(-x @ inputs["beta"] - inputs["intercept"])))
    assert replay["correct"] == [45, 48, 48]
    assert replay["ci"][0] < 0 < replay["ci"][1]

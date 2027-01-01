import json

import pytest

from gaspulse import agent, confidence
from gaspulse import checkpoint as cp


def test_saved_windows_and_live_isolation():
    before = cp.study.LIVE.read_bytes()
    report = cp.simulate()
    assert report == json.loads(cp.CARD.read_text())
    assert cp.study.LIVE.read_bytes() == before
    for p in report.values():
        assert len(p["curve"]) == p["origins"] - 251
        assert p["exceeded"] == sum(v[3] >= 145 for v in p["curve"])
        for i, block in enumerate(p["blocks"]):
            point = p["curve"][-1 - 252 * i]
            assert point == [block["start"], block["last"], block["end"], block["signal"]]
            assert block["n"] == 252


def test_last_checkpoint_matches_forward_scorer():
    archive = json.loads(agent.AUDIT.read_text())
    decisions = json.loads(confidence.AUDIT.read_text())
    report = {"calls": {}, "scores": {}}
    for day in list(sorted(archive))[-252:]:
        row = archive[day]
        base = row["votes"]["return21"]
        call = decisions.get(day, dict(base=base, signal=base, switched=False, physical=None))
        report["calls"][day] = {
            "signals": {"confidence": {k: v for k, v in call.items() if k not in ("end", "actual")}}
        }
        report["scores"][day] = {"7": dict(actual=row["actual"], end=row["end"])}
    expected = confidence.summary(confidence.settled(report, 252))
    latest = json.loads(cp.CARD.read_text())["all"]["blocks"][0]
    assert all(latest[k] == v for k, v in expected.items())
    assert latest["fallback"] == 26


def test_incomplete_window():
    with pytest.raises(ValueError, match="Incomplete"):
        cp.panel({})

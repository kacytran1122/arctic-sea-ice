import json
from datetime import UTC, datetime, timedelta

import numpy as np

from gaspulse import agent, study


def test_audit_and_feedback_cutoff():
    rows = json.loads(agent.AUDIT.read_text())
    ref = json.loads((agent.DATA / "seven.json").read_text())
    card = json.loads(agent.CARD.read_text())
    assert card["n"] == len(ref) == 1051
    assert card["base"] == sum(not r["actual"] for r in ref.values())
    assert card["signal"] == sum(rows[k]["signal"] == r["actual"] for k, r in ref.items())
    for stamp in list(sorted(ref))[::29]:
        settled = [rows[k] for k in sorted(rows) if rows[k]["end"] <= stamp]
        choice = agent.choose(settled[-126:])
        assert rows[stamp]["choice"] == choice
        assert rows[stamp]["signal"] == rows[stamp]["votes"][choice]
        assert rows[stamp]["end"] == ref[stamp]["end"]


def test_returns_and_window_causality():
    days = list(range(50))
    prices = np.exp(np.arange(50) * 0.01)
    before = dict(agent.signals(days, prices))
    prices[-1] *= 2
    after = dict(agent.signals(days, prices))
    assert np.isclose(before["return5"]["48"], 0.05)
    assert np.isclose(before["vol21"]["48"], 0)
    assert np.isclose(before["gap5"]["48"], 0.02)
    for k in before:
        assert before[k]["48"] == after[k]["48"]


def test_expert_votes_live_match_replay():
    prices = {study.END - timedelta(days=i): 30 + np.cos(i) for i in reversed(range(220))}
    replay = agent.experts(prices)
    truncated = dict(list(prices.items())[:-7])
    key = str(max(truncated))
    assert agent.experts(truncated, True)[key]["votes"] == replay[key]["votes"]


def test_live_lock_and_settle():
    now = datetime(2026, 12, 29, 5, tzinfo=UTC)
    prices = {study.END - timedelta(days=i): float(100 + i % 9) for i in reversed(range(220))}
    stamp = str(study.END)
    log = {
        "calls": {stamp: {"anchor": study.daily["fingerprint"](100.0), "signals": {}}},
        "scores": {},
    }
    agent.lock(log, prices, now.replace(hour=12))
    assert not log["calls"][stamp]["signals"]
    agent.lock(log, prices, now)
    frozen = json.dumps(log["calls"])
    assert "agent" in log["calls"][stamp]["signals"]
    agent.lock(log, prices, now.replace(hour=9))
    assert frozen == json.dumps(log["calls"])
    for i in range(1, 8):
        prices[study.END + timedelta(days=i)] = 101.0
        study.update(log, prices, {k: {} for k in study.KEYS}, now + timedelta(days=10))
        assert ("7" in log["scores"][stamp]) == (i == 7)
    assert log["scores"][stamp]["7"]["actual"]
    assert frozen == json.dumps(log["calls"])

import json
from datetime import UTC, datetime

import numpy as np
import pytest

from gaspulse import regime as r


def test_state_definition():
    prices = np.ones(274)
    assert r.classify(prices) == "nonpositive-normal"
    prices[-1] = 2
    assert r.classify(prices) == "positive-elevated"
    prices[-1] = 0.5
    assert r.classify(prices) == "nonpositive-elevated"


def test_selector_uses_only_settled_disagreements_in_regime():
    win = dict(state="A", actual=True, physical=True, base=False, end="2025-03-04")
    loss = dict(win, actual=False)

    def selection(rows):
        return r.decide("2025-03-04", "A", False, True, rows)

    assert not selection([win] * 11)["signal"]
    ignored = [dict(win, end="2025-03-05"), dict(win, state="B"), dict(win, base=True)]
    result = selection([win] * 7 + [loss] * 5 + ignored)
    assert result["n"] == 12 and not result["signal"]
    assert selection([win] * 8 + [loss] * 5)["signal"]
    assert selection([loss] * 20 + [win] * 60)["wins"] == 60


def test_regime_replay():
    rows = json.loads(r.AUDIT.read_text())
    card = json.loads(r.CARD.read_text())
    assert r.summary(rows) == card
    assert card["signal"] - card["base"] == 2 * card["corrected"] - card["changed"]
    history = []
    for day, row in sorted(rows.items()):
        expected = r.decide(day, row["state"], row["base"], row["physical"], history)
        assert all(row[k] == v for k, v in expected.items())
        history.append(row)


def test_revision_block_and_live_lock():
    d = r.study.END + r.study.DAY
    day = str(d)
    now = datetime(2026, 12, 30, 6, tzinfo=UTC)
    market = {d - i * r.study.DAY: 30.0 for i in reversed(range(274))}
    signals = {"agent": {"votes": {"return21": False}}, "physical": {"signal": True}}
    entry = {"signals": signals, "anchor": "changed"}
    report = {"calls": {day: entry}, "scores": {}}
    with pytest.raises(ValueError, match="anchor"):
        r.lock(report, market, now)
    assert "regime" not in signals
    entry["anchor"] = r.study.daily["fingerprint"](30.0)
    r.lock(report, market, now.replace(hour=12))
    assert "regime" not in signals
    r.lock(report, market, now)
    frozen = signals["regime"].copy()
    r.lock(report, market, now.replace(hour=9))
    assert signals["regime"] == frozen

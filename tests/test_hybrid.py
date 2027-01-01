import json
from datetime import UTC, datetime
from unittest.mock import patch

import numpy as np
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler

from gaspulse import hybrid as h


def test_hybrid_frozen_replay():
    rows, summary = h.evaluate()
    assert rows == json.loads(h.AUDIT.read_text())
    assert summary == json.loads(h.CARD.read_text())
    assert summary["signal"] - summary["base"] == 2 * summary["corrected"] - summary["changed"]


def test_compare_independent_fit_and_exclude_pending():
    experts = json.loads(h.agent.AUDIT.read_text())
    x = h.features(json.loads(h.fundamentals.INPUTS.read_text()), experts)
    for day in list(x)[140::90]:
        settled = [k for k in x if k < day and experts[k]["end"] <= day]
        predicted = h.predict(day, x, experts)
        assert predicted["n"] == len(settled)
        available = {k: experts[k] for k in settled}
        assert h.predict(day, {k: v for k, v in x.items() if k <= day}, available) == predicted
        for key, width in (("control", 6), ("signal", 10)):
            design = np.array([x[k][:width] for k in settled])
            y = [1 if experts[k]["actual"] else -1 for k in settled]
            scaler = StandardScaler().fit(design)
            model = Ridge(alpha=100).fit(scaler.transform(design), y)
            assert predicted[key] == bool(model.predict(scaler.transform([x[day][:width]]))[0] > 0)


def test_live_guard_and_idempotence():
    day = h.study.END
    key = str(day)
    now = datetime(2026, 12, 29, 6, tzinfo=UTC)
    signals = {"agent": {"votes": dict.fromkeys(h.PRICE, False)}}
    report = {
        "calls": {key: {"anchor": h.study.daily["fingerprint"](30.0), "signals": signals}},
        "scores": {},
    }
    market = {day: 30.0}
    h.lock(report, market, now)
    assert "hybrid" not in signals
    signals["physical"] = {"inputs": json.loads(h.fundamentals.INPUTS.read_text())[key]}
    h.lock(report, market, now.replace(hour=12))
    assert "hybrid" not in signals
    with patch.object(h, "datetime") as clock:
        clock.now.return_value = now
        h.lock(report, market, now)
    old = signals["hybrid"].copy()
    signals["agent"]["votes"]["return21"] = True
    h.lock(report, market, now)
    assert signals["hybrid"] == old

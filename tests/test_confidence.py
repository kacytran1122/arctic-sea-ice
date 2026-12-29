import json
from datetime import UTC, datetime

from gaspulse import confidence as c
from gaspulse import study


def test_gate_support_and_overlap():
    def decide(n, wins, spacing=7, physical=True):
        history = {
            str(1000 + i * spacing): dict(
                end=str(1007 + i * spacing), state="A", physical=True, base=False, actual=i < wins
            )
            for i in range(n)
        }
        return c.decide("3000", "A", False, physical, history)

    assert not decide(11, 11)["switched"]
    assert not decide(12, 9)["switched"]
    assert decide(12, 10)["switched"]
    assert not decide(12, 12, 1)["switched"]
    assert not decide(12, 12, physical=None)["switched"]
    assert decide(90, 90)["n"] == 60


def test_gate_replay():
    rows, card = c.evaluate()
    assert rows == json.loads(c.AUDIT.read_text())
    assert card == json.loads(c.CARD.read_text())
    assert card["changed"] == 0 and not card["passes"]
    assert card["signal"] == card["base"] == 597


def test_forward_checkpoint_uses_first_issued_only():
    report = dict(calls={}, scores={})
    d = study.END
    for i in range(253):
        key = str(d + i * study.DAY)
        report["calls"][key] = dict(
            signals=dict(confidence=dict(signal=True, base=True, switched=False, physical=None))
        )
        if i:
            report["scores"][key] = {"7": dict(end=str(d + (i + 7) * study.DAY), actual=i != 252)}
    now = datetime(2026, 12, 29, 15, tzinfo=UTC)
    c.update(report, {d: 30.0}, now)
    assert "forwardTest" not in report
    report["scores"][str(d)] = {"7": dict(end=str(d + 7 * study.DAY), actual=True)}
    c.update(report, {d: 30.0}, now)
    assert report["forwardTest"]["signal"] == 252
    assert not report["forwardTest"]["passes"]


def test_gate_price_fallback_and_reference_guard():
    now = datetime(2026, 12, 29, 6, tzinfo=UTC)
    d = study.END
    prices = {d - i * study.DAY: 30.0 for i in reversed(range(274))}
    signals = dict(agent=dict(votes=dict(return21=True)))
    entry = dict(signals=signals, anchor="revised")
    log = dict(calls={str(d): entry}, scores={})
    c.update(log, prices, now)
    assert "confidence" not in signals and log["overrideBlocked"] == str(d)
    entry["anchor"] = study.daily["fingerprint"](30.0)
    c.update(log, prices, now)
    frozen = signals["confidence"].copy()
    assert frozen["signal"] and frozen["physical"] is None
    signals["physical"] = dict(signal=False)
    c.update(log, prices, now)
    assert frozen == signals["confidence"]

import json
from datetime import UTC, datetime

from gaspulse import selective as s
from gaspulse import study


def test_replay_every_window():
    ledger = json.loads(s.AUDIT.read_text())
    card = json.loads(s.CARD.read_text())
    assert card == s.summary(ledger)
    rows = [r for day, r in ledger.items() if day >= "2022-01-01"]
    assert len(card["curve"]) == 995
    for i, (count, hits) in enumerate(card["curve"]):
        issued = [r for r in rows[i : i + 252] if r["signal"] is not None]
        assert count == len(issued)
        assert hits == sum(r["actual"] == r["signal"] for r in issued)
        assert all(r["signal"] == r["base"] for r in issued)


def test_threshold_and_unsettled():
    prior = {f"{i:03d}": dict(end="200", strength=1.0) for i in range(160)}
    prior["190"] = dict(end="210", strength=500)

    def decision(x, agreement=True):
        return s.decision("200", dict(strength=x, signal=False), prior, not agreement)

    assert decision(1.0)["signal"] is None
    assert decision(1.1)["signal"] is False
    assert decision(1.1, False)["signal"] is None
    assert decision(2)["n"] == 160


def test_live_abstention_is_final_and_price_revision_is_separate(monkeypatch):
    day = study.END + study.DAY
    now = datetime(2026, 12, 30, 6, tzinfo=UTC)
    stamp = str(day)
    signals = {"confidence": {"base": True, "signal": True}}
    entry = dict(anchor="revised", signals=signals)
    report = dict(calls={stamp: entry}, scores={})
    prices = {day: 30.0}
    s.update(report, prices, now)
    assert report["progress7"][stamp] is None and "selective" not in signals
    entry["anchor"] = study.daily["fingerprint"](30.0)
    monkeypatch.setattr(s, "margins", lambda *_: {stamp: dict(signal=True, strength=0)})
    s.update(report, prices, now)
    assert signals["selective"]["signal"] is None
    monkeypatch.setattr(s, "margins", lambda *_: {stamp: dict(signal=True, strength=100)})
    s.update(report, prices, now)
    assert signals["selective"]["signal"] is None
    prices[day + study.DAY] = 31.0
    s.update(report, prices, now)
    assert report["progress7"][stamp] == 1

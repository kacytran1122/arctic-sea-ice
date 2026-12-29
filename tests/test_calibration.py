import json
from datetime import UTC, datetime

import pytest

from gaspulse import calibration as cal
from gaspulse import study


def test_replay():
    rows, card = cal.evaluate()
    assert rows == json.loads(cal.AUDIT.read_text())
    assert card == json.loads(cal.CARD.read_text())
    base = json.loads(cal.accuracy.AUDIT.read_text())
    assert all((r["signal"] is None) == (base[d]["signal"] is None) for d, r in rows.items())
    assert len(card["curve"]) == 995
    assert (card["issued"], card["hits"], card["changed"]) == (345, 199, 22)
    assert card["exceeded"] == 535 and card["improved"] == 415
    assert card["raw"] > card["probability"] > 209 / 345
    assert card["before"] < card["after"]


def test_settlement_and_reversal():
    d = "2026-12-29"
    r = dict(estimate=0.7, signal=False, actual=True, end=d)
    history = {
        "2026-12-01": r,
        "2026-12-02": dict(r, end="2026-12-30"),
        "2026-12-03": dict(r, estimate=0.699),
        "2026-12-04": dict(r, signal=None),
        d: r,
    }
    p = cal.decide(d, r, history)
    assert p["n"] == 1 and p["probability"] == pytest.approx(12.5 / 21)
    assert p["signal"] is False
    assert cal.decide(d, dict(signal=None), history)["probability"] is None
    losses = {f"2026-11-{i:02}": r for i in range(1, 11)}
    p = cal.decide(d, r, losses)
    assert p["signal"] is True
    assert p["confidence"] == 1 - p["probability"]


def test_live(monkeypatch, tmp_path):
    path = tmp_path / "history"
    path.write_text("{}")
    monkeypatch.setattr(cal.accuracy, "AUDIT", path)
    d = study.END + study.DAY
    now = datetime(2026, 12, 30, 3, tzinfo=UTC)
    market = {d: 30.0}
    signals = {"accuracy": dict(estimate=0.63, signal=True)}
    current = dict(signals=signals, anchor="changed")
    past = str(d - 10 * study.DAY)
    report = dict(
        calls={
            str(d): current,
            past: dict(signals=dict(accuracy=signals["accuracy"], calibration=dict(signal=False))),
        },
        scores={past: {"7": dict(actual=True, end=str(d))}},
    )
    cal.update(report, market, now)
    current["anchor"] = study.daily["fingerprint"](30.0)
    cal.update(report, market, now.replace(hour=12))
    assert "calibration" not in signals
    cal.update(report, market, now)
    assert signals["calibration"]["hits"] == 1
    cal.update(report, market, now.replace(hour=9))
    assert signals["calibration"]["issued"] == now.isoformat()

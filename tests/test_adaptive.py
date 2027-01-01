import json
from datetime import UTC, datetime

from gaspulse import adaptive, study


def test_thresholds_and_matured_only():
    day = "2026-12-29"

    def choose(p):
        return adaptive.decide(day, True, p, "normal", history)

    loss = dict(base=True, actual=False, estimate=0.5, state="normal", end=day)
    history = {f"2026-11-{i:02}": dict(loss, actual=i > 9) for i in range(1, 16)}
    history["2026-12-01"] = dict(loss, state="other")
    history["2026-12-02"] = dict(loss, estimate=0.55)
    history["2026-12-03"] = dict(loss, end="2026-12-30")
    assert choose(0.50) == dict(n=15, signal=False, state="normal", errors=9)
    assert choose(0.55)["signal"] and choose(0.49999)["signal"]
    history["2026-11-01"]["actual"] = True
    assert choose(0.54)["signal"]
    history = {str(study.END - i * study.DAY): loss for i in range(11)}
    assert choose(0.54)["signal"]
    history = {str(study.END - i * study.DAY): dict(loss, actual=i < 40) for i in range(70)}
    assert choose(0.54)["errors"] == 0


def test_replay_and_settled_windows():
    rows = adaptive.evaluate()
    assert rows == json.loads(adaptive.AUDIT.read_text())
    card = adaptive.summary(rows)
    assert card == json.loads(adaptive.CARD.read_text())
    assert len(rows) == 1751 and len(card["curve"]) == 1500
    assert sum(day < "2022" <= r["end"] for day, r in rows.items()) == 7
    for first, last, base, fixed, trial in card["curve"]:
        window = [r for day, r in rows.items() if first <= day <= last]
        assert len(window) == 252
        for key, n in zip(("base", "fixed", "signal"), (base, fixed, trial), strict=True):
            assert sum(r[key] == r["actual"] for r in window) == n


def test_live_pair(monkeypatch, tmp_path):
    path = tmp_path / "history"
    path.write_text("{}")
    monkeypatch.setattr(adaptive, "AUDIT", path)
    now = datetime(2026, 12, 29, 7, tzinfo=UTC)
    day = now.date() - study.DAY
    prices = {day - i * study.DAY: 30.0 for i in reversed(range(274))}
    row = dict(signal=False, confidence=0.52, progress=0, anchor=study.daily["fingerprint"](30.0))
    old = str(day - 10 * study.DAY)
    report = dict(
        matched={str(day): row, old: dict(row, result=dict(actual=True, end=str(day)))},
        adaptive={old: dict(signal=True, state="nonpositive-normal")},
    )
    adaptive.update(report, prices, now.replace(hour=12))
    adaptive.update(report, {**prices, day: 31.0}, now)
    row["progress"] = 1
    adaptive.update(report, prices, now)
    assert str(day) not in report["adaptive"]
    row["progress"] = 0
    adaptive.update(report, prices, now)
    adaptive.update(report, prices, now.replace(hour=9))
    call = report["adaptive"][str(day)]
    assert call["issued"] == now.isoformat()
    assert call["errors"] == 1 and call["signal"] is False

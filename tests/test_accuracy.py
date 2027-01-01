import json
from datetime import UTC, datetime

from gaspulse import accuracy as a
from gaspulse import study


def test_windows():
    rows = json.loads(a.AUDIT.read_text())
    card = json.loads(a.CARD.read_text())
    assert a.summary(rows) == card
    calls = []
    for d, r in sorted(rows.items()):
        if d < "2022-01-01":
            continue
        decision = a.decide(d, r["base"], r["state"], rows)
        assert decision.items() <= r.items()
        calls.append(r)
    assert len(calls) == 1246
    assert len(card["curve"]) == 995
    for i, point in enumerate(card["curve"]):
        issued = [r for r in calls[i : i + 252] if r["signal"] is not None]
        assert point == [len(issued), sum(r["signal"] == r["actual"] for r in issued)]
    assert sum(h > 0.572 * n for n, h in card["curve"]) == 564


def test_cutoff():
    def choose():
        return a.decide("2026-12-29", False, "a", rows)

    rows = {
        str(i): dict(end="2026-12-29", state="a", base=False, actual=i >= 20) for i in range(30)
    }
    rows["100"] = dict(rows["0"], end="2026-12-30")
    rows["101"] = dict(rows["0"], base=True)
    rows["102"] = dict(rows["0"], state="b")
    # Use ISO dates in chronological order
    rows = {str(study.END - (200 - int(k)) * study.DAY): v for k, v in rows.items()}
    assert choose()["signal"] is False
    assert choose()["estimate"] == 0.6
    rows[min(rows)]["actual"] = True
    assert choose()["signal"] is None
    del rows[max(k for k, v in rows.items() if v["actual"])]
    assert choose()["n"] == 29 and choose()["signal"] is None


def test_live(monkeypatch, tmp_path):
    now = datetime(2026, 12, 30, 3, tzinfo=UTC)
    d = now.date() - study.DAY
    market = {d - i * study.DAY: 30.0 for i in reversed(range(274))}
    path = tmp_path / "archive"
    monkeypatch.setattr(a, "AUDIT", path)
    prior = {
        str(d - i * study.DAY): dict(
            end=str(d), state="nonpositive-normal", base=True, actual=i <= 126
        )
        for i in reversed(range(10, 150))
    }
    path.write_text(json.dumps(prior))
    signals = {"agent": {"votes": {"return21": True}}}
    entry = dict(signals=signals, anchor="revised")
    old = str(d - 7 * study.DAY)
    shadow = dict(state="nonpositive-normal", base=True, signal=None)
    report = dict(
        calls={str(d): entry, old: dict(signals=dict(accuracy=shadow))},
        scores={old: {"7": dict(actual=True, end=str(d))}},
    )
    a.update(report, market, now)
    assert "accuracy" not in signals
    entry["anchor"] = study.daily["fingerprint"](30.0)
    a.update(report, market, now.replace(hour=12))
    assert "accuracy" not in signals
    a.update(report, market, now)
    assert signals["accuracy"]["n"] == 126
    assert signals["accuracy"]["hits"] == 118
    assert signals["accuracy"]["signal"] is True
    a.update(report, market, now.replace(hour=9))
    assert signals["accuracy"]["issued"] == now.isoformat()

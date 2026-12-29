import json
from datetime import UTC, datetime

from gaspulse import adaptive, selector, study


def test_replay():
    choices, card = selector.evaluate()
    assert choices == json.loads(selector.AUDIT.read_text())
    assert card == json.loads(selector.CARD.read_text())
    assert card["hits"] == 1022 and card["fixed"] == 1030
    archive = json.loads(adaptive.AUDIT.read_text())
    assert len(card["curve"]) == 1500
    for start, end, *counts in card["curve"]:
        dates = [d for d in archive if start <= d <= end]
        assert len(dates) == 252
        assert sum(choices[d]["signal"] == archive[d]["actual"] for d in dates) == counts[-1]
    assert card["above"][-1] == sum(r[-1] > 252 * 0.588 for r in card["curve"])


def test_prior_settled_disagreements_only():
    day = "2026-12-29"
    row = dict(base=False, fixed=True, signal=False, state="a")
    loss = dict(row, actual=False, end=day)

    def choose():
        return selector.decide(day, row, history)

    history = {
        str(study.END - i * study.DAY): dict(loss, actual=i >= 6, state="b" if i >= 6 else "a")
        for i in range(11)
    }
    assert choose()["choice"] == "fixed"
    history["2026-11-01"] = dict(loss, actual=True, state="b")
    history["2026-11-02"] = dict(loss, end="2026-12-30")
    history["2026-11-03"] = dict(loss, fixed=False)
    assert choose() == dict(
        choice="base", signal=False, n=12, scores=dict(base=12, fixed=6, signal=12)
    )
    history["2026-11-01"]["signal"] = True
    assert choose()["choice"] == "signal"
    assert selector.decide(day, dict(row, fixed=False), history)["choice"] == "consensus"
    history = {str(study.END - i * study.DAY): dict(loss, actual=i % 2 == 0) for i in range(60)}
    assert choose()["choice"] == "fixed" and choose()["n"] == 40


def test_live_lock(monkeypatch, tmp_path):
    path = tmp_path / "history"
    path.write_text("{}")
    monkeypatch.setattr(adaptive, "AUDIT", path)
    now = datetime(2026, 12, 29, 8, tzinfo=UTC)
    day = now.date() - study.DAY
    key = str(day)
    row = dict(signal=False, progress=0, anchor=study.daily["fingerprint"](30.0))
    log = dict(matched={key: row}, reverse={key: dict(signal=True)})
    market = {day: 30.0}
    selector.update(log, market, now)
    log["adaptive"] = {key: dict(signal=False, state="a")}
    selector.update(log, market, now.replace(hour=12))
    selector.update(log, {day: 31.0}, now)
    row["progress"] = 1
    selector.update(log, market, now)
    assert "selector" not in log
    row["progress"] = 0
    old = str(day - 10 * study.DAY)
    log["matched"][old] = dict(row, result=dict(end=key, actual=True))
    log["adaptive"][old] = dict(signal=True, state="a")
    log["reverse"][old] = dict(signal=True)
    log["selector"] = {old: dict(signal=False)}
    selector.update(log, market, now)
    selector.update(log, market, now.replace(hour=9))
    call = log["selector"][key]
    assert call["issued"] == now.isoformat()
    assert call["signal"] and call["scores"] == dict(fixed=2, signal=2, base=0)

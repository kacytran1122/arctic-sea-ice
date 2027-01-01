import json
from datetime import UTC, datetime

from gaspulse import daily_replay, reverse, study


def test_band_edges():
    for side in (True, False):
        assert reverse.direction(side, 0.49999) == side
        assert reverse.direction(side, 0.50) != side
        assert reverse.direction(side, 0.54999) != side
        assert reverse.direction(side, 0.55) == side


def test_every_window():
    card = reverse.evaluate()
    assert card == json.loads(reverse.CARD.read_text())
    before = json.loads(daily_replay.CARD.read_text())
    assert len(card["curve"]) == 995
    assert card["hits"] == 746 and card["changed"] == 305
    assert card["above"] == 695 and card["wins"] == 836
    for i, (original, trial, n) in enumerate(card["curve"]):
        old, size = before["nearby"]["curve"][i]
        assert original == before["all"]["curve"][i][0]
        assert size == n
        assert trial == original - old + (size - old)


def test_live_pair():
    now = datetime(2026, 12, 29, 7, tzinfo=UTC)
    day = now.date() - study.DAY
    prices = {day: 30.0}
    row = dict(signal=False, confidence=0.521, progress=0, anchor=study.daily["fingerprint"](30.0))
    log = dict(matched={str(day): row})
    reverse.update(log, prices, now.replace(hour=12))
    reverse.update(log, {day: 31.0}, now)
    for flag, value in [("progress", 1), ("suspended", True), ("result", {})]:
        row[flag] = value
        reverse.update(log, prices, now)
        del row[flag]
        row["progress"] = 0
    assert "reverse" not in log
    reverse.update(log, prices, now)
    reverse.update(log, prices, now.replace(hour=9))
    assert log["reverse"][str(day)] == dict(issued=now.isoformat(), signal=True)
    assert row["signal"] is False

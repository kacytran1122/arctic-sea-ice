from datetime import UTC, date, datetime, timedelta

import pytest

from gaspulse import paper


def test_entry_lag_and_costs():
    days = [f"2020-01-0{i}" for i in range(1, 9)]
    rows = {days[0]: dict(base=True, fixed=False, signal=True, end=days[-1], actual=True)}
    picks = {days[0]: dict(signal=False)}
    prices = [10, 20, 19, 18, 17, 16, 15, 14]
    result = paper.replay(days, prices, rows, picks)
    assert result["net"] == [-6.12, 5.88, -6.12, 5.88]
    assert result["drawdown"] == [6.12, 0.06, 6.12, 0.06]
    assert result["wins"] == [0, 1, 0, 1]
    assert result["curve"][-1] == result["net"]
    assert result["stress"][1] == 5.76
    with pytest.raises(ValueError):
        paper.replay(days, prices[:-1] + [9], rows, picks)


def test_live_quotes(monkeypatch):
    d = date(2026, 12, 28)
    now = datetime(2026, 12, 29, 9, tzinfo=UTC)
    market = {d: 55.0}
    log = {
        k: {str(d): dict(issued=now.isoformat(), signal=i % 2 == 0)}
        for i, k in enumerate(paper.BOOKS)
    }
    log["matched"][str(d)].update(anchor=paper.study.daily["fingerprint"](55.0), progress=0)
    paper.update(log, market, now.replace(hour=12))
    assert log["paper"]["orders"] == {}
    paper.update(log, market, now)
    order = log["paper"]["orders"][str(d)]
    assert order["symbol"] == "TTFG27.NYM" and "entry" not in order
    market[d + timedelta(days=1)] = 77

    def fail(*_):
        raise ValueError

    monkeypatch.setattr(paper.matched, "lookup", fail)
    paper.update(log, market, now + timedelta(days=1))
    assert log["paperFailed"] and "entry" not in order
    monkeypatch.setattr(paper.matched, "lookup", lambda sym, day: 50 + (day - d).days)
    paper.update(log, market, now + timedelta(days=1))
    assert order["open"] == [-0.12] * 4 and order["entry"] == 51
    for i in range(2, 8):
        market[d + timedelta(days=i)] = 100 + i
    monkeypatch.setattr(paper.matched, "lookup", lambda *_: 57)
    paper.update(log, market, now + timedelta(days=7))
    assert order["net"] == [5.88, -6.12, 5.88, -6.12]
    assert "open" not in order and not log["paperFailed"]
    monkeypatch.setattr(paper.matched, "lookup", fail)
    paper.update(log, market, now + timedelta(days=8))
    assert order["entry"] == 51 and order["mark"] == 57 and not log["paperFailed"]

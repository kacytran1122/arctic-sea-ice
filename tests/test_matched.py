import json
from datetime import UTC, date, datetime

import pytest

from gaspulse import matched as m
from gaspulse import study

D = date(2026, 12, 28)
NOW = datetime(2026, 12, 29, 9, tzinfo=UTC)


def test_validate():
    name = m.symbol(D, 1)
    assert name == "TTFF27.NYM" and m.symbol(D, 2) == "TTFG27.NYM"
    stamp = int(datetime(2026, 12, 28, 5, tzinfo=UTC).timestamp())
    result = dict(
        meta=dict(symbol=name, currency="EUR", exchangeName="NYM", instrumentType="FUTURE"),
        timestamp=[stamp],
        indicators=dict(quote=[dict(close=[30.0])]),
    )
    raw = json.dumps(dict(chart=dict(result=[result])))
    assert m.parse(raw, name, D) == 30
    with pytest.raises(ValueError):
        m.parse(raw, name, D + study.DAY)
    with pytest.raises(ValueError):
        m.parse(raw, "TTFG27.NYM", D)
    with pytest.raises(ValueError):
        m.parse(raw.replace("EUR", "USD"), name, D)


def test_match(monkeypatch):
    monkeypatch.setattr(m, "lookup", lambda name, d: 30.00001 if name == "TTFF27.NYM" else 31)
    assert m.match(D, 30) == "TTFF27.NYM"
    assert m.match(D, 31) == "TTFG27.NYM"
    with pytest.raises(ValueError):
        m.match(D, 32)
    monkeypatch.setattr(m, "lookup", lambda name, d: 30)
    with pytest.raises(ValueError):
        m.match(D, 30)


def test_forward(monkeypatch):
    monkeypatch.setattr(m, "match", lambda d, v: m.symbol(d, 1))
    monkeypatch.setattr(
        m.agent, "experts", lambda market, live: {str(D): dict(votes=dict(return21=False))}
    )
    prices = {D - study.DAY * i: 30.0 for i in reversed(range(274))}
    old = {str(D): dict(anchor="revised", signals={})}
    log = dict(calls=old, scores={})
    for h in (3, 12):
        m.update(log, prices, NOW.replace(hour=h))
        assert not log["matched"]
    m.update(log, prices, NOW)
    row = log["matched"][str(D)]
    assert row["target"] == "2027-01-07" and row["signal"] is False
    assert log["calls"][str(D)]["anchor"] == "revised"
    m.update(log, prices, NOW.replace(hour=10))
    assert row["issued"] == NOW.isoformat()
    m.update(log, {**prices, D: 31.0}, NOW)
    assert row["suspended"]
    for i in (1, 2, 3, 7, 8, 9):
        prices[D + i * study.DAY] = 31.0
    m.update(log, prices, NOW.replace(hour=3) + 9 * study.DAY)
    assert row["progress"] == 6 and "result" not in row
    prices[D + 10 * study.DAY] = 31.0
    with monkeypatch.context() as ctx:

        def unavailable(d, v):
            raise ValueError

        ctx.setattr(m, "match", unavailable)
        m.update(log, prices, NOW.replace(hour=3) + 10 * study.DAY)
        assert log["matchedFailed"] and "result" not in row
    m.update(log, prices, NOW.replace(hour=3) + 10 * study.DAY)
    assert row["result"]["actual"] is True
    prices[D + 10 * study.DAY] = 29.0
    m.update(log, prices, NOW + 11 * study.DAY)
    assert row["result"]["actual"] is True

from datetime import UTC, date, datetime, timedelta

import numpy as np
import pytest

from gaspulse import equal, paper


def test_pair_windows():
    trades = np.array([[0, 2, 2, 1], [2, 1, 1, 2], [3, 1, 1, 3]])
    assert equal.windows(trades, 2) == dict(n=2, wins=[1, 0, 0, 0], ties=[0, 2, 2, 1])


def test_hold_through_stop(monkeypatch):
    ref = date(2026, 12, 28)
    now = datetime(2026, 12, 29, 9, tzinfo=UTC)
    market = {ref - timedelta(days=i): 50.0 + i % 2 for i in range(21)}
    data = {
        k: {str(ref): dict(issued=now.isoformat(), signal=i % 2 == 0)}
        for i, k in enumerate(paper.BOOKS)
    }
    data["matched"][str(ref)].update(anchor=paper.study.daily["fingerprint"](50.0), progress=0)
    paper.update(data, market, now)
    order = data["paper"]["orders"][str(ref)]
    size = order["sizing"]["size"]
    assert 0 < size < 1 and size == order["risk"]["size"]
    quotes = [50, 46, 45, 49, 51, 52, 54]
    monkeypatch.setattr(paper.matched, "lookup", lambda _, d: quotes[(d - ref).days - 1])
    for i in range(1, 8):
        market[ref + timedelta(days=i)] = 50.0 + i
        paper.update(data, market, now + timedelta(days=i))
        if i == 3:
            assert order["risk"]["positions"][0]["net"] < 0
            assert order["sizing"]["open"][0] == pytest.approx(-5.12 * size)
    assert order["sizing"]["net"] == pytest.approx([size * 3.88, -size * 4.12] * 2)
    assert "open" not in order["sizing"]
    assert order["net"] == [3.88, -4.12] * 2

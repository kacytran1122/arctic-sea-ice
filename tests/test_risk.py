from datetime import UTC, datetime

import numpy as np
import pytest

from gaspulse import risk


def test_distance_uses_only_past_twenty_changes_and_locks():
    assert risk.sizing([10000] + [10] * 21) == (0.5, 1.0)
    with pytest.raises(ValueError):
        risk.sizing([1] * 20)
    order = {"sides": [1, -1]}
    now = datetime.now(UTC)
    risk.lock(order, [1, 5] * 11, now)
    dist = order["risk"]["distance"]
    assert dist == pytest.approx(2 * np.std([4, -4] * 10, ddof=1))
    assert dist * order["risk"]["size"] == pytest.approx(1)
    risk.lock(order, [1] * 21, now)
    assert order["risk"]["distance"] == dist


def test_close_trigger_delayed_exit_and_missing_price():
    days = list(range(8))
    prices = [10, 10, 8, 5, 11, 12, 14, 13]
    sides = [1, -1, 1, -1]
    result, _, _ = risk.simulate(
        prices,
        days_as_strings := [f"2026-12-0{i + 1}" for i in days],
        [sides],
        [(2, 0.5)],
        True,
        True,
    )
    assert result["early"] == [1, 1, 1, 1]
    assert result["net"] == [-2.56, -2.06, -2.56, -2.06]
    overlay = dict(distance=2, size=0.5, seen=[], positions=[{} for _ in sides])
    order = dict(risk=overlay, symbol="TTFG27.NYM", sides=sides)

    def quote(_, day):
        return prices[days_as_strings.index(day)]

    risk.advance(
        order, days_as_strings[1:], lambda s, d: None if d == days_as_strings[3] else quote(s, d)
    )
    assert overlay["seen"] == days_as_strings[1:3]
    assert overlay["positions"][0]["trigger"] == days_as_strings[2]
    assert "net" not in overlay["positions"][0]
    risk.advance(order, days_as_strings[1:], quote)
    assert overlay["positions"][0]["exit"] == days_as_strings[3]
    assert [r["net"] for r in overlay["positions"]] == result["net"]
    risk.advance(order, days_as_strings[1:], lambda *_: pytest.fail("rewrote fill"))


def test_no_false_same_close_fill():
    prices = [2, 10, 10, 10, 10, 10, 7, 12]
    days = [f"2026-01-0{i}" for i in range(1, 9)]
    result, _, _ = risk.simulate(prices, days, [[1] * 4], [(2, 0.5)], True, True)
    assert result["early"] == [0] * 4
    assert result["net"] == [0.94] * 4

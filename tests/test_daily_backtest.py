from datetime import date, timedelta
from runpy import run_path

from seaice import paths
from seaice.daily import DayRow

replay = run_path(str(paths.ROOT / "scripts/daily_backtest.py"))["replay"]


def test_reporting_lags_and_same_target(monkeypatch):
    target = date(2024, 6, 1)
    rows = [DayRow(target - timedelta(days=i), i == 0, 10, 10, 10, 10, True) for i in range(30)]
    seen = []

    def estimate(history, latest, issued, lead):
        assert target == issued + timedelta(days=lead)
        assert latest.day == issued - timedelta(days=2)
        assert max(history) == issued - timedelta(days=8)
        seen.append(lead)
        return {"p": 0.5}

    monkeypatch.setitem(replay.__globals__, "estimate", estimate)
    result = replay(rows, target, target + timedelta(days=1))[2024]
    assert sorted(seen) == [1, 3, 7, 14]
    assert result["year"] == result["season"]
    for c in result["year"].values():
        assert c.n == c.opens == c.hits == c.repeatErrors == 1
        assert c.falseOpens == 0
        assert c.squaredError == 0.25


def test_preliminary_target_unscored():
    target = date(2024, 2, 29)
    rows = [DayRow(target, True, 20, 30, 40, 50, False)]
    result = replay(rows, target, target + timedelta(days=1))[2024]
    assert result["season"] == {}
    assert all(c.n == 0 and c.days == 1 for c in result["year"].values())

from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest

from seaice import outlook, paired, paths
from seaice.daily import read_table


@pytest.fixture
def first(tmp_path):
    now = datetime(2026, 12, 28, 6, tzinfo=UTC)
    rows = [r for r in read_table(paths.DAILY_TABLE) if r.day <= now.date() - timedelta(days=2)]
    outlook.update(rows, now, tmp_path)
    return now, rows


def test_live_pair_and_shared_outcome(first, tmp_path):
    now, rows = first
    original = (tmp_path / "issues" / "2026-12-28.json").read_bytes()
    paired.issue_trend(rows, now, tmp_path)
    result = outlook.dashboard(rows, tmp_path)["issues"][0]
    assert result["trendIssued"] == now.isoformat()
    assert len(result["forecasts"]) == 4
    assert all(
        0 <= f["trend"] <= 1 and not f["fallback"] and "score" not in f for f in result["forecasts"]
    )
    paired.issue_trend([], now + timedelta(hours=1), tmp_path)
    assert outlook.dashboard(rows, tmp_path)["issues"][0] == result
    assert (tmp_path / "issues" / "2026-12-28.json").read_bytes() == original
    target = replace(rows[-1], day=now.date() + timedelta(days=1), open=True, final=False)
    later = now + timedelta(days=3)
    outlook.update([*rows, target], later, tmp_path)
    assert "score" not in outlook.dashboard(rows, tmp_path)["issues"][0]["forecasts"][0]
    outlook.update([*rows, replace(target, final=True)], later, tmp_path)
    f = outlook.dashboard(rows, tmp_path)["issues"][0]["forecasts"][0]
    assert f["score"]["trendError"] == pytest.approx((1 - f["trend"]) ** 2)
    assert f["score"]["error"] == pytest.approx((1 - f["p"]) ** 2)
    assert "trendError" not in outlook.read(tmp_path / "scores" / "2026-12-28-1.json")


def test_no_backfill_and_explicit_fallback(first, tmp_path):
    now, rows = first
    paired.issue_trend(rows, now + timedelta(days=1), tmp_path)
    assert not (tmp_path / "trend").exists()
    paired.issue_trend(rows[-3:], now, tmp_path)
    f = outlook.dashboard(rows, tmp_path)["issues"][0]["forecasts"]
    assert all(x["fallback"] and x["p"] == x["trend"] for x in f)


def test_reject_different_input(first, tmp_path):
    now, rows = first
    with pytest.raises(ValueError, match="Input state"):
        paired.issue_trend([replace(rows[-1], open=not rows[-1].open)], now, tmp_path)

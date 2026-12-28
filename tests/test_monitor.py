from datetime import date

import pytest

from seaice import paths
from seaice.daily import DayRow, read_table
from seaice.forecast import ISSUE_DATES
from seaice.ledger import load_all, save
from seaice.monitor import record_plan, verify
from seaice.publish import complete_open_days, make_forecast, score
from seaice.season import all_seasons


def test_monitor(tmp_path):
    day = date(2027, 5, 29)
    rows = [DayRow(day, False, 1, 1, 1, 1, False)]
    site = {"dataThrough": str(day)}
    maps = {"latest": {"day": str(day)}}
    verify(day, rows, site, maps, [], tmp_path, 10)
    with pytest.raises(ValueError, match="satellite"):
        verify(date(2027, 6, 9), rows, site, maps, [], tmp_path, 10)
    with pytest.raises(ValueError, match="Missing 2027 june"):
        verify(date(2027, 6, 1), rows, site, maps, [], tmp_path, 10)
    with pytest.raises(ValueError, match="sync"):
        verify(day, rows, site, {"latest": {"day": "2027-05-28"}}, [], tmp_path, 10)


def test_planning_is_once_only(tmp_path):
    rows = [r for r in read_table(paths.DAILY_TABLE) if r.day.year <= 2026]
    record_plan(date(2027, 6, 2), rows, tmp_path)
    assert not list(tmp_path.iterdir())
    record_plan(date(2027, 6, 1), rows, tmp_path)
    original = (tmp_path / "2027.json").read_bytes()
    record_plan(date(2027, 6, 1), [], tmp_path)
    assert (tmp_path / "2027.json").read_bytes() == original


def test_rehearse_both_issues_and_scoring(tmp_path):
    rows = [r for r in read_table(paths.DAILY_TABLE) if r.day <= date(2026, 12, 26)]
    for issue in ISSUE_DATES:
        day = issue.day(2026)
        known = [r for r in rows if r.day < day]
        f = make_forecast(known, complete_open_days(all_seasons(known)), issue, day)
        save(tmp_path, f)
    saved = load_all(tmp_path)
    assert [f.issue for f in saved] == ["june", "july"]
    for f in saved:
        assert score(f, [r for r in rows if r.day <= date(2026, 11, 14)]) is None
        assert not score(f, [r for r in rows if r.day <= date(2026, 11, 15)])["final"]
        assert score(f, rows)["final"]
        assert score(f, rows)["openDays"] == 51
    day = str(rows[-1].day)
    site = {
        "dataThrough": day,
        "seasons": [{"year": 2026, "openDays": 51}],
        "saved": [
            dict(year=f.year, issue=f.issue, days=f.days, score=score(f, rows)) for f in saved
        ],
    }
    maps = {"latest": {"day": day}}
    verify(rows[-1].day, rows, site, maps, saved, tmp_path, 5)
    site["saved"][0]["score"] = None
    with pytest.raises(ValueError, match="mismatch"):
        verify(rows[-1].day, rows, site, maps, saved, tmp_path, 5)

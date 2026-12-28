import json
from dataclasses import replace
from datetime import UTC, date, datetime, timedelta

import pytest

from seaice import feeds, outlook, paths
from seaice.daily import read_table


def test_freeze_score_and_replay(tmp_path):
    rows = read_table(paths.DAILY_TABLE)
    now = datetime(2026, 12, 28, 3, tzinfo=UTC)
    rows = [r for r in rows if r.day <= date(2026, 12, 26)]
    outlook.update(rows, now, tmp_path)
    issue = tmp_path / "issues" / "2026-12-28.json"
    original = issue.read_bytes()
    record = json.loads(original)
    assert [f["target"] for f in record["forecasts"]] == [
        "2026-12-29",
        "2026-12-31",
        "2027-01-04",
        "2027-01-11",
    ]
    assert all(0 < f["p"] < 1 for f in record["forecasts"])
    outlook.update(rows[:-1], now, tmp_path)
    assert issue.read_bytes() == original
    target = replace(rows[-1], day=date(2026, 12, 29), final=False, open=True)
    later = now + timedelta(days=3)
    outlook.update([*rows, target], later, tmp_path)
    assert not (tmp_path / "scores").exists()
    outlook.update([*rows, replace(target, final=True)], later, tmp_path)
    result = outlook.dashboard(rows, tmp_path)["issues"][0]["forecasts"][0]
    assert result["score"]["baseline"] == 1
    assert result["score"]["error"] == pytest.approx((1 - result["p"]) ** 2)
    outlook.update([*rows, replace(target, final=True, open=False)], later, tmp_path)
    assert outlook.dashboard(rows, tmp_path)["issues"][0]["forecasts"][0] == result
    assert issue.read_bytes() == original
    outlook.update(rows, now + timedelta(days=10), tmp_path)
    assert len(list((tmp_path / "issues").glob("*"))) == 2


def test_never_use_issue_year_or_missing_targets():
    row = read_table(paths.DAILY_TABLE)[-1]
    issued = date(2028, 2, 28)
    latest = replace(row, day=issued - timedelta(days=1), open=True)
    history = {date(2028, 2, 1) + timedelta(days=i): True for i in range(45)}
    with pytest.raises(ValueError):
        outlook.estimate(history, latest, issued, 1)
    for year in range(2008, 2028):
        for i in range(45):
            history[date(year, 2, 1) + timedelta(days=i)] = False
    forecast = outlook.estimate(history, latest, issued, 1)
    assert forecast["n"] == 300 and not forecast["matched"]
    assert forecast["p"] == 1 / 302


def test_port_coverage_and_cache(tmp_path, monkeypatch):
    def item(day, name):
        return dict(attributes=dict(date=day, portname=name, portcalls=0))

    items = [item("2026-12-01", p) for p in feeds.PORTS] + [item("2026-12-02", "Pevek")]
    monkeypatch.setattr(feeds, "get", lambda _: json.dumps(dict(features=items)))
    monkeypatch.setattr(feeds, "ROOT", tmp_path)
    feeds.refresh("calls", lambda: feeds.calls(2026))
    feeds.refresh("calls", lambda: {})
    assert json.loads((tmp_path / "calls.json").read_text()) == {"2026-12-01": [0] * 5}
    items.append(items[0])
    with pytest.raises(ValueError):
        feeds.half(2026, True)

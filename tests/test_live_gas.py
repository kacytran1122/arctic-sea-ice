import json
from datetime import UTC, date, datetime

import numpy as np
import pytest

from seaice import live_gas as g
from seaice.simulation import build, route


def test_chart():
    html = "labels:['24.12.2026','25.12.2026'], label: 'THE Day Ahead', data:[65.04, ]"
    assert g.parse(html) == {date(2026, 12, 24): 65.04}
    with pytest.raises(ValueError):
        g.parse(html.replace("65.04, ", "65.04"))


def test_daily_and_monthly(tmp_path, monkeypatch):
    now = datetime(2026, 12, 31, 9, tzinfo=UTC)
    d = now.date()
    trend = tmp_path / "trend" / f"{d}.json"
    g.write_once(
        trend,
        dict(
            issued=now.isoformat(),
            input="2026-12-29",
            forecasts=[dict(lead=7, p=0.9, target="2027-01-07", fallback=False)],
        ),
    )
    q = {date(y, 12, 30): 40 for y in range(2021, 2027)}
    q.update({date(y, 1, 7): 41 if y < 2024 else 38 for y in range(2022, 2027)})
    m = {str(y) + "-12": 31 for y in range(2021, 2027)}
    m.update({str(y) + "-01": 32 for y in range(2022, 2027)})
    g.issue(now, q, m, tmp_path)
    week = tmp_path / "gas/week"
    month = tmp_path / "gas/month"
    call = g.track(now, q, m, week)
    assert call["latest"]["ice"] and not call["latest"]["calendar"]
    assert not call["score"]["n"]
    q[date(2026, 12, 30)] = 70
    g.issue(now, q, m, tmp_path)
    assert g.track(now, q, m, week) == call
    q[date(2027, 1, 8)] = 42
    later = datetime(2027, 2, 5, tzinfo=UTC)
    result = g.track(later, q, m, week)
    assert result["score"] == dict(n=1, ice=1, calendar=0, different=1)
    q[date(2027, 1, 8)] = 30
    assert g.track(later, q, m, week) == result
    m["2027-01"] = 36
    assert not g.track(now, q, m, month)["score"]["n"]
    assert g.track(later, q, m, month)["score"]["calendar"] == 1
    assert g.shift(date(2024, 2, 29), 1) == date(2023, 2, 28)


def test_poll(tmp_path, monkeypatch):
    monkeypatch.setattr(g, "ROOT", tmp_path)
    g.write_once(tmp_path / "PNGASEUUSDM.json", {})
    monkeypatch.setattr(
        g, "get", lambda url: "labels:['24.12.2002'], label: 'THE Day Ahead', data:[52]"
    )
    g.main()
    out = tmp_path / "gas-live.json"
    assert not g.read(out)["failed"]
    monkeypatch.setattr(g, "get", lambda url: "changed schema")
    g.main()
    assert g.read(out)["failed"] and g.read(out)["quotes"] == [["2002-12-24", 52]]


def test_routes():
    assert route(np.array([[25, 0, 25]]), [0], [2]) is None
    assert route(np.full((1, 25), 25), [0], [24])["days"] == 1
    results = build(json.loads(g.paths.MAPS.read_text()))
    assert results["routes"]["2026-09-15"]["0"]["days"] > 0
    assert results["backup"][0][3] == 3
    assert results["backup"][2][3] == pytest.approx(
        3 - results["capacity"] * 0.1 * 720 / 1e6, abs=1e-6
    )

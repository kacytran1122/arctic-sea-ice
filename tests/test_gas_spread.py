import json
from datetime import UTC, date, datetime, timedelta

import pytest

from seaice import gas_spread as gas

NOW = datetime(2026, 12, 28, 22, tzinfo=UTC)
D = NOW.date()
DAY = timedelta(days=1)


def test_paired_skips_mismatches_and_today():
    rates = gas.fx('<Cube><Cube time="2026-12-24"><Cube currency="USD" rate="1.1"/></Cube></Cube>')
    day = D - 4 * DAY
    ttf = {day: 34.12141633, D: 30, day + DAY: 45}
    jkm = {day: 10, D: 10, day + DAY: 15}
    assert gas.paired(ttf, jkm, rates | {D: 1}, D) == {"2026-12-24": -1}
    assert gas.paired({D: 2}, jkm, rates, D) == {}


def test_daily_row_and_latest_are_separate():
    html = """<meta name="last-updated" content="2026-12-28T00:00:00Z">
    <meta name="currency" content="USD"><meta name="price" content="19.9">USD/MMBtu
    <tr><th>Dec 24, 2026</th><td>$<!-- -->18.20</td><td>$900</td><td>aggregated</td></tr>"""
    daily, last = gas.quote(html, "jkm")
    assert daily == {date(2026, 12, 24): 18.2}
    assert last["value"] == 19.9
    with pytest.raises(ValueError):
        gas.quote(html, "ttf")


def test_forward_call_frozen_and_no_raw_data(monkeypatch, tmp_path):
    monkeypatch.setattr(gas, "ROOT", tmp_path)
    monkeypatch.setattr(gas, "read_table", lambda p: [])
    monkeypatch.setattr(gas, "normal", lambda *args: 0.5)
    forecast = {
        "issued": NOW.isoformat(),
        "input": "2026-12-26",
        "forecasts": [{"lead": 7, "p": 0.75, "target": "2027-01-04", "fallback": False}],
    }
    (tmp_path / "trend").mkdir()
    (tmp_path / "trend" / "2026-12-28.json").write_text(json.dumps(forecast))
    prices = {"2026-12-24": 1.0}
    assert gas.issue(NOW, prices, forecast, 0.75) is None
    assert gas.issue(NOW - DAY, prices, forecast, 0.25) is None
    report = {}
    values = {"jkm": {"value": 771.1, "asof": NOW.isoformat()}}
    gas.refresh(report, NOW, prices, values)
    gas.refresh(report, NOW + timedelta(hours=1), {"2026-12-24": 2.0}, values)
    assert "771.1" not in json.dumps(report)
    assert report["series"] == prices
    call = report["calls"][str(D)]
    assert not call["higher"] and call["issued"] == NOW.isoformat()
    series = prices | {"2027-01-05": -1}
    gas.settle(D + 10 * DAY, series, report["calls"])
    assert "end" not in call
    gas.settle(D + 11 * DAY, series, report["calls"])
    assert call["correct"] and call["down"]
    gas.settle(D + 12 * DAY, series | {"2027-01-04": 3}, report["calls"])
    assert call["end"] == "2027-01-05"


def test_ties_and_missing_windows():
    calls = {"day": dict(target="2026-12-24", base="2026-12-17", higher=True)}
    gas.settle(D, {"2026-12-24": 1, "2026-12-17": 1}, calls)
    assert not any(calls["day"][k] for k in ["up", "down", "correct"])
    missing = {"day": dict(target="2026-12-24")}
    gas.settle(D, {}, missing)
    assert missing["day"]["end"] is None


def test_end_to_end_public_export_and_recovery(tmp_path, monkeypatch):
    def sample(currency, unit, price, symbol):
        return f"""<meta name="price" content="777.75">
        <meta name="last-updated" content="2020-12-25T12:30:00Z">
        <meta name="currency" content="{currency}">{unit}
        <tr><td>Dec 24, 2020</td><td>{symbol}{price}</td><td>aggregated</td></tr>"""

    feeds = {
        gas.URLS["ttf"]: sample("EUR", "MWh", 34.12, "€"),
        gas.URLS["jkm"]: sample("USD", "MMBtu", 13, "$"),
        gas.URLS["fx"]: '<Cube time="2020-12-24"><Cube currency="USD" rate="1.1"/></Cube>',
    }
    monkeypatch.setattr(gas, "ROOT", tmp_path)
    monkeypatch.setattr(gas, "REPORT", tmp_path / "test.json")
    monkeypatch.setattr(
        gas.subprocess, "check_output", lambda cmd, timeout: feeds[cmd[-1]].encode()
    )
    gas.main()
    old = json.loads(gas.REPORT.read_text())
    assert old["series"] == {"2020-12-24": 2.0}
    assert not old["failed"] and not old["calls"]
    assert "777.75" not in gas.REPORT.read_text()
    for body in [
        "<error>",
        "<Cube/>",
        '<Cube time="2020-12-23"><Cube currency="USD" rate="1"/></Cube>',
    ]:
        feeds[gas.URLS["fx"]] = body
        gas.main()
        failure = json.loads(gas.REPORT.read_text())
        assert failure["failed"] and failure["series"] == old["series"]
    feeds[gas.URLS["fx"]] = '<Cube time="2020-12-24"><Cube currency="USD" rate="1.3"/></Cube>'
    gas.main()
    restored = json.loads(gas.REPORT.read_text())
    assert not restored["failed"] and restored["series"] == old["series"]


def test_invalid_market_sources():
    with pytest.raises(ValueError):
        gas.fx('<Cube time="2020-12-24"><Cube currency="USD" rate="NaN"/></Cube>')
    with pytest.raises(ValueError):
        gas.quote('<meta name="currency" content="EUR">USD/MMBtu', "jkm")

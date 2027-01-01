import json
from copy import deepcopy
from datetime import UTC, datetime, timedelta

import pytest

from gaspulse import forward252 as trial

DAY = trial.FIRST
NOW = datetime(2026, 12, 30, 9, 17, tzinfo=UTC)


def record(day=DAY):
    d = str(day)
    stamp = (NOW + (day - DAY)).isoformat()
    log = {name: {d: dict(signal=i % 2 == 0, issued=stamp)} for i, name in enumerate(trial.MODELS)}
    log["matched"][d].update(progress=0, contract="TTFF27.NYM", target="2027-01-08")
    log["paper"] = dict(
        quotes={},
        asOf=d,
        orders={
            d: dict(
                symbol="TTFG27.NYM",
                queued=stamp,
                sides=[1, -1, 1, -1],
                sizing=dict(locked=stamp, size=0.5),
            )
        },
    )
    return log


def test_locked_release():
    manifest = trial.verify()
    live = json.loads((trial.ROOT / "data/observatory/gaspulse.json").read_text())
    assert live["trial252"]["lock"] == manifest
    assert all(d >= str(DAY) for d in live["trial252"]["members"])


def test_before_launch_late_or_incomplete():
    previous = DAY - timedelta(days=1)
    assert trial.eligible(record(previous), previous, NOW - timedelta(days=1)) is None
    r = record()
    assert trial.eligible(r, DAY, NOW.replace(hour=12)) is None
    r["selector"].clear()
    trial.update(r, {DAY: 1}, NOW, "v")
    assert not r["trial252"]["members"]
    trial.update(r, {DAY: 1}, NOW.replace(hour=15), "v")
    assert r["trial252"]["missed"] == [str(DAY)]
    with pytest.raises(ValueError):
        trial.update(r, {DAY: 1}, NOW, "altered")


def test_seven_closes_and_locked_fills():
    log = record()
    days = [DAY + timedelta(days=i) for i in range(8)]

    def run(i):
        trial.update(log, days[: i + 1], NOW + timedelta(days=i), "v")

    run(0)
    run(0)
    members = log["trial252"]["members"]
    assert len(members) == 1
    row = members[str(DAY)]
    book = log["paper"]
    o = book["orders"][str(DAY)]
    o.update(entryDay=str(days[1]), entry=50, mark=50)
    book["quotes"]["TTFG27.NYM/" + o["entryDay"]] = 50
    book["asOf"] = o["entryDay"]
    o["sizing"]["open"] = [-0.06] * 4
    run(1)
    assert row["open"] == [-0.06] * 4
    o["sizing"].pop("open")
    run(6)
    assert "net" not in row and "open" not in row
    o.update(exitDay=str(days[7]), mark=52, net=[1.88, -2.12] * 2)
    book["quotes"]["TTFG27.NYM/" + o["exitDay"]] = 52
    o["sizing"]["net"] = [0.94, -1.06] * 2
    with pytest.raises(ValueError):
        run(6)
    run(7)
    assert row["net"] == [0.94, -1.06] * 2
    o["sizing"]["net"] = [0] * 4
    run(7)
    assert row["net"] == [0.94, -1.06] * 2


def test_cap_and_one_final():
    with pytest.raises(ValueError):
        trial.final_test([[1] * 4] * 251)
    day = DAY + timedelta(days=252)
    log = record(day)
    members = {str(DAY + timedelta(days=i)): dict(net=[1, 0, -1, 1]) for i in range(252)}
    t = log["trial252"] = dict(members=members, lock="v", target=252, missed=[])
    trial.update(log, [day], NOW + timedelta(days=252), "v")
    assert len(members) == 252 and t["final"]["passed"] == [True, False, False, True]
    original = deepcopy(t)
    trial.update(log, [day], NOW + timedelta(days=253), "v")
    assert t == original


def test_monitor_detects_changed_frozen_calls():
    from seaice.monitor import verify_gaspulse

    log = record()
    trial.update(log, [DAY], NOW, trial.verify())
    log.update(close=str(DAY), checked=NOW.isoformat())
    verify_gaspulse(log, log, NOW)
    log["trial252"]["members"][str(DAY)]["sides"][0] = -1
    with pytest.raises(ValueError, match="disagree"):
        verify_gaspulse(log, log, NOW)

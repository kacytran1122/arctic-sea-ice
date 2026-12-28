import json
from datetime import UTC, datetime, timedelta

from seaice import paths
from seaice.taiwan import candidates, merge, parse, port_time

NOW = datetime(2026, 12, 28, 1, tzinfo=UTC)


def events(kind=5, origin="RUSAB Sabetta", ship="B73", call="A1"):
    header = "預報" if kind == 5 else "實際進港"
    text = f"""<OPEN_DATA><DESCRIPTION>{header}</DESCRIPTION><SHIPS><SHIP>
    <PORT>KHH</PORT><VISA_NO>{call}</VISA_NO><IMO>9750725</IMO><STATUS>進港</STATUS>
    <SHIP_TYPE>{ship}</SHIP_TYPE><BEFORE_PORT>{origin}</BEFORE_PORT>
    <VESSEL_ENAME>Test</VESSEL_ENAME><ETA_DT>2026/12/28 下午 01:05:00</ETA_DT>
    <ACT_PORT_DT>2026/12/28 下午 02:30:00</ACT_PORT_DT>
    </SHIP></SHIPS></OPEN_DATA>"""
    return parse(text.encode("cp950"), "KHH", kind)


def test_first_eta_and_actual():
    calls = {}
    merge(calls, events(), NOW)
    merge(calls, events(), NOW)
    e = events()[0]
    merge(calls, [e | dict(at=e["at"] + timedelta(hours=1))], NOW)
    merge(calls, events(6), NOW + timedelta(hours=6))
    (trip,) = candidates(dict(calls=calls))
    assert len(trip["estimates"]) == 2
    assert trip["estimates"][0]["time"] == "2026-12-28T13:05:00+08:00"
    assert trip["actual"]["time"] == "2026-12-28T14:30:00+08:00"
    assert not trip["review"]
    assert port_time("2026/12/28 上午 12:01:00").hour == 0


def test_no_backfill_or_wrong_origin():
    calls = {}
    assert not events(ship="B72")
    merge(calls, events(origin="RUULU Ust-Luga"), NOW)
    assert not candidates(dict(calls=calls))
    merge(calls, events(6, call="A2"), NOW + timedelta(hours=7))
    (trip,) = candidates(dict(calls=calls))
    assert not trip["estimates"]
    merge(calls, events(6), NOW + timedelta(hours=7))
    assert candidates(dict(calls=calls))[0]["review"]


def test_report_counts():
    months = json.loads((paths.SITE_DATA.parent / "yamal-east.json").read_text())
    assert [len(set(m["ships"])) for m in months] == [2, 8, 8, 10, 9]

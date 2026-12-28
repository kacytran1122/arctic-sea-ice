from datetime import UTC, datetime

from seaice.east_ports import YAMAL, board, history, ingest, movements, yokohama

NOW = datetime(2026, 8, 6, tzinfo=UTC)


def event(kind, port, day, imo="1234567"):
    return imo, "Vessel", kind, port, f"2026-08-{day:02d}T00:00:00+00:00"


def test_imo_only_and_first_seen_before_entry():
    state = dict(events={}, estimates={})
    port = "negishi-lng"
    ingest(
        state,
        [
            event("out", YAMAL, 1),
            event("eta", port, 14),
            event("eta", port, 15),
            event("in", port, 16, "2234567"),
        ],
        NOW,
    )
    assert movements(state)[1] == []
    ingest(state, [event("in", port, 16)], NOW)
    assert movements(state)[1][0]["eta"] == event("eta", port, 14)[4]
    ingest(state, [event("in", "other", 9)], NOW)
    assert not movements(state)[1]


def test_no_retroactive_estimate_or_ambiguous_link():
    state = dict(events={}, estimates={})
    ingest(
        state,
        [event("out", YAMAL, 1), event("in", "incheon-lng", 5), event("eta", "incheon-lng", 7)],
        NOW,
    )
    assert movements(state)[1][0]["eta"] is None
    ingest(state, [event("in", "dalian-lng", 5)], NOW)
    assert not movements(state)[1]


def test_public_tables():
    table = (
        '<tr><td><a href="/vessel/1234567">Vessel →</a></td>'
        "<td>LNG Tanker</td><td>2026-08-01 00:00</td></tr>"
    )
    p = "".join(
        f"<h2>{h}</h2><table>{table if i == 1 else ''}</table>"
        for i, h in enumerate(
            ["Recent confirmed arrivals", "Recent confirmed departures", "Expected arrivals"]
        )
    )
    expected = [event("out", YAMAL, 1)]
    assert board(p, YAMAL) == expected
    h = """<title>Vessel IMO 1234567</title><table class="port-calls-table">
    <tr><th>Date (UTC)</th></tr><tr><td>Departure</td>
    <td><a href="/port/yamal-lng">Yamal LNG</a></td><td>2026-08-01 00:00 UTC</td></tr></table>"""
    assert history(h, "1234567") == expected


def test_distinct_berth_fields():
    cells = [""] * 18
    cells[0] = "SIGN<BR>LNG SHIP"
    cells[6] = "Dock"
    cells[8] = "08/06 12:20<br>08/07 00:00"
    cells[10] = "08/06 11:00<br>08/06 12:30"
    cells[12] = "08/06 15:15<br>08/07 09:00"
    page = "予定情報 実績情報<tr>" + "".join(f"<td>{c}</td>" for c in cells) + "</tr>"
    r = yokohama(page, NOW.date(), set())[0][1]
    assert r["planned"] == "2026-08-06T12:20:00+09:00"
    assert r["actual"] == "2026-08-06T15:15:00+09:00"

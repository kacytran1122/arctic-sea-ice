import json
from datetime import UTC, datetime, timedelta

from seaice.arrivals import british, french_detail, merge
from seaice.bookings import score

NOW = datetime(2026, 12, 28, 10, tzinfo=UTC)
CALL = dict(
    key="UK-A-12-Dragon", name="A", origin="Test", port="UK", eta="2026-12-29T12:00", actual=None
)


def test_first_estimate_and_settlement():
    calls = []
    merge(calls, [CALL], NOW)
    changed = CALL | dict(eta="2026-12-29T17:00")
    merge(calls, [changed, changed], NOW + timedelta(hours=6))
    assert calls[0]["eta"] == CALL["eta"] and len(calls[0]["changes"]) == 1
    arrival = CALL | dict(actual="2026-12-29T14:00", eta=None)
    merge(calls, [arrival, arrival], NOW + timedelta(days=2))
    assert len(calls) == 1 and calls[0]["minutes"] == 120 and calls[0]["status"] == "arrived"


def test_missing_never_becomes_a_delay():
    calls = []
    merge(calls, [CALL | dict(actual="2026-12-27T10:00")], NOW)
    assert not calls
    merge(calls, [CALL], NOW)
    merge(calls, [], NOW + timedelta(days=10))
    assert calls[0]["status"] == "missing" and not calls[0]["actual"]


def table(rows):
    return "".join("<tr>" + "".join("<td>" + v + "</td>" for v in row) + "</tr>" for row in rows)


def test_ports():
    def uk(url):
        return table(
            [
                ["ETA" if url.endswith("4") else "Arrival time", "Ship", "Ship Type"],
                ["2026-12-29 12:00:00", "A", "LNG Tanker", "12", "Test", "Dragon No1", "Agent"],
            ]
        )

    assert british([], uk)[0] == CALL
    result = french_detail(
        table(
            [
                [],
                [],
                ["ETA", "Arrivé sur rade"],
                ["29/12/2026 04:58", "29/12/2026 05:40"],
                [],
                [],
                ["", "", "", "", "Accostage"],
                ["", "", "", "", "29/12/2026 09:12"],
                [],
                [],
                ["Nom Bateau A", "N° de Lloyd 1234567"],
            ]
        ),
        "A",
    )
    assert result["actual"] == "2026-12-29T05:40" and result["berth"] == "2026-12-29T09:12"


def test_forward_only(tmp_path):
    for folder in ["arrival-evidence", "arrival-signals"]:
        (tmp_path / folder).mkdir()
    r = dict(
        day="2027-07-01",
        imo="1234567",
        terminal="Example",
        origin="Sabetta",
        country="Japan",
        booking=dict(
            departure="2027-07-01T12:00Z",
            scheduled="2027-07-20T09:00Z",
            published="2027-06-30T10:00Z",
            source="booking",
        ),
        arrival=dict(time="2027-07-23T00:00Z", source="port"),
    )
    (tmp_path / "arrival-evidence/test.json").write_text(json.dumps(r))
    for hour, n in [("13", 0), ("12", 0), ("11", 1)]:
        (tmp_path / "arrival-signals/2027-07-01.json").write_text(
            json.dumps(dict(saved=f"2027-07-01T{hour}:00Z", eligible=True, alert=True))
        )
        assert score(tmp_path) == dict(calls=n, late=n, detected=n, falseAlarms=0)

import json
from runpy import run_path

import pytest

from seaice.paths import ROOT

study = run_path(str(ROOT / "scripts/scheduled_delay.py"))
label = study["label"]


def test_no_verified_arrivals():
    r = study["replay"]()
    assert r == json.loads((ROOT / "web/public/scheduled-delay.json").read_text())
    assert (r["total"], r["tracks"], r["bookings"], r["escorts"], r["matched"]) == (59, 1, 0, 0, 0)
    assert r["scores"] is None and r["passed"] is None


def test_booking_gate():
    row = dict(
        day="2024-08-01",
        booking=dict(
            source="schedule",
            departure="2024-08-01T12:00Z",
            published="2024-07-30T10:00Z",
            scheduled="2024-08-20T12:00Z",
        ),
    )
    assert label(row) is None
    row["arrival"] = dict(source="port", time="2024-08-22T12:00Z")
    assert label(row) is False
    row["arrival"]["time"] = "2024-08-22T12:01Z"
    assert label(row) is True
    row["booking"]["published"] = "2024-08-01T12:01Z"
    with pytest.raises(ValueError):
        label(row)

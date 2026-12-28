import json
from runpy import run_path

from seaice.paths import ROOT

study = run_path(str(ROOT / "scripts/voyage_alerts.py"))


def test_voyage_filter():
    r = study["replay"]()
    assert r == json.loads((ROOT / "web/public/voyage-alerts.json").read_text())
    assert (r["detected"], r["falseAlarms"], r["p"]) == (12, 18, 0.5)
    assert len({(x["day"], x["imo"]) for x in r["rows"]}) == 59
    assert sum(x["thickness"] is None for x in r["rows"]) == 22
    assert sum(x["arc7"] for x in r["rows"]) == 45
    assert sum(bool(x["report"]) for x in r["rows"]) == 5


def test_no_suppression_when_uncertain():
    row = dict(day="2021-07-15", imo="9737187", wind=7, east=0, thickness=0)
    assert study["enrich"](row)["clear"]
    for change in [
        dict(imo="unknown"),
        dict(wind=8),
        dict(east=-0.1),
        dict(thickness=0.5),
        dict(thickness=None),
        dict(day="2021-07-14"),
    ]:
        assert not study["enrich"](row | change)["clear"]

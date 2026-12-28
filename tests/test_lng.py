import json
import runpy

from seaice import paths

lng = runpy.run_path(str(paths.ROOT / "scripts/lng.py"))


def test_share_and_flat_rates():
    actual = lng["outcomes"]()
    # Five Asia voyages in both months, but fewer total departures in August.
    assert actual["2025-08"] == [False, False, True]
    assert actual["2025-09"] == [False, True, True]
    assert actual["2024-10"] == [False, True, False]


def test_published_lng():
    report = lng["replay"]()
    assert json.loads((lng["PUBLIC"] / "lng.json").read_text()) == report
    rows = report["results"]
    assert len({(r["lead"], r["market"]) for r in rows}) == 12
    assert [r["baseline"] for r in rows] == [6, 4, 4] * 4
    assert [sum(r["original"]) for r in rows] == [3] * 12
    assert [sum(r["trend"]) for r in rows] == [4] * 6 + [2] * 3 + [4] * 3

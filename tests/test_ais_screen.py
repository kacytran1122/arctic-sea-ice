import runpy
from pathlib import Path

ais = runpy.run_path(str(Path(__file__).resolve().parents[1] / "scripts/ais_screen.py"))


def test_ais_screen():
    header = "mmsi,base_date_time,longitude,latitude,a,b,c,vessel_name,imo"
    row = "123,2026-07-15T00:00:00,-169,65,,,,,IMO 9750749"
    result = ais["screen"](
        [
            header,
            row,
            row,
            "124,2026-07-15T01:00:00,170,65,,,,Georgiy  Ushakov,",
            "125,2026-07-15T02:00:00,-120,35,,,,USHAKOV,0",
        ],
        {"9750749": "GEORGIY USHAKOV"},
    )
    assert result["messages"] == 4
    assert result["bering"] == 3
    assert len(result["candidates"]) == 2


def test_published_sample():
    report = ais["load"]("web/data/ais-screen.json")
    trips, ships = ais["roster"]()
    assert len(trips) == report["voyages"] == 33
    assert report["ships"] == ships
    assert len(ships) == 16
    assert sum(f["messages"] for f in report["files"]) == 28834650
    assert all(f["bering"] == 0 and not f["candidates"] for f in report["files"])


def test_season_coverage_is_explicit():
    from datetime import date, timedelta

    sample = ais["load"]("web/data/ais-screen.json")
    season = ais["load"]("web/data/ais-season.json")
    assert season["ships"] == sample["ships"]
    days = season["days"]
    assert list(days) == [str(date(2026, 7, 1) + timedelta(days=i)) for i in range(153)]
    for day, row in days.items():
        if day < "2026-10-01":
            assert row[0] > 0 and 0 <= row[1] <= row[0] and 0 <= row[2] <= row[0]
        else:
            assert row is None
    for old in sample["files"]:
        assert days[old["day"]] == [old["messages"], old["bering"], len(old["candidates"])]

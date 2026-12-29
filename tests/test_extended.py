import json

from gaspulse.extended import DATA, ROOT, anchorages, report, score


def test_archive_scorecard():
    rows = json.loads((DATA / "seven.json").read_text())
    original = json.loads((DATA / "replay.json").read_text())["all"]["7"]
    card = report(rows, original)
    assert card == json.loads((ROOT / "web/data/seven.json").read_text())
    assert set(card["years"]) == {str(y) for y in range(2022, 2027)}
    assert all(k < r["end"] <= "2026-12-28" and r["n"] >= 160 for k, r in rows.items())
    assert all(rows[k]["actual"] == r["actual"] for k, r in original.items())
    assert card["early"]["last"] < min(original)
    assert card["full"]["n"] == sum(x["n"] for x in card["years"].values())


def test_paired_blocks():
    rows = {str(i): dict(signal=True, base=True, actual=True) for i in range(34)}
    result = score(rows, True)
    assert result["gainCI"] == [0, 0]
    assert result["hitCI"] == [100, 100]


def test_completed_visits(tmp_path):
    visit = dict(
        mmsi=12,
        dok_id=7011,
        shiptypelevel5="LNG Tanker",
        start_time="2022-05-03T23:45",
        end_time="2022-05-04T00:15",
    )
    path = tmp_path / "visits"
    data = [
        visit,
        visit,
        dict(visit, mmsi=13, end_time="2022-05-04T00:14"),
        dict(visit, mmsi=14, dok_id=7009),
    ]
    path.write_text(json.dumps(dict(success=True, data=data)))
    counts = anchorages([path])
    assert counts["2022-05-03"] == 0
    assert counts["2022-05-04"] == 1

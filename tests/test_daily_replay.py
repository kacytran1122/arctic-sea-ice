import json

from gaspulse import accuracy, daily_replay


def test_replay_matches_the_dashboard():
    audit = json.loads(daily_replay.AUDIT.read_text())
    result = daily_replay.evaluate(audit)
    assert result == json.loads(daily_replay.CARD.read_text())
    assert result["matchedExact"]["n"] == 0
    assert result["matchedExact"]["ci"] is None
    assert result["verified"]["n"] == 11
    assert all(len(r["curve"]) == 995 for r in result.values())


def test_each_window_excludes_nonmatches():
    reference = json.loads(accuracy.AUDIT.read_text())
    rows = [r for day, r in sorted(reference.items()) if day >= "2022-01-01"]
    exact = json.loads(daily_replay.CARD.read_text())["exact"]
    assert len(rows) == 1246
    assert [exact["hits"], exact["n"]] == [11, 23]
    assert sum(n == 0 for h, n in exact["curve"]) == 448
    for i, point in enumerate(exact["curve"]):
        selected = [r for r in rows[i : i + 252] if 0.5205 <= r["estimate"] < 0.5215]
        assert point == [sum(r["base"] == r["actual"] for r in selected), len(selected)]

from pathlib import Path
from runpy import run_path

import pytest

module = run_path(str(Path(__file__).resolve().parents[1] / "scripts/yamal_duration.py"))
read = module["read"]
match = module["match"]
score = module["score"]


def test_duration_coverage():
    roster = read("web/data/yamal-audit.json")
    report = read("web/data/yamal-duration.json")
    rows = report["rows"]
    assert len(rows) == 37
    assert [r["voyage"] for r in rows] == [r["voyage"] for r in roster]
    for status in ("confirmed", "provisional"):
        group = [r for r in rows if r["status"] == status]
        assert score(group) == report[status]
    assert all(
        "alarm" not in r for r in rows if r["status"] in ("excluded", "missing", "noHistory")
    )
    assert report["confirmed"]["n"] == 0
    assert report["provisional"]["slow"] == 0


def test_duration_boundaries():
    key = "2026-09 Ship"
    row = dict(voyage=key, inSeason=True, leads=[dict(imo="1234567", departed="2026-09-01")])
    evidence = {
        key: dict(
            imo="1234567",
            source="port",
            arrival="2026-09-21",
            nextSabetta="2026-10-20",
            terminal="Test",
            country="China",
        )
    }
    history = [dict(day=f"{y}-09-01", days=18, country="China") for y in (2020, 2021, 2022)]
    assert match(row, evidence, history[:2])["status"] == "noHistory"
    assert not match(row, evidence, history)["slow"]
    evidence[key]["arrival"] = "2026-09-22"
    assert match(row, evidence, history)["slow"]
    row["leads"] *= 2
    with pytest.raises(ValueError, match="Ambiguous"):
        match(row, evidence, history)


def test_supplement_never_substitutes_delivery_for_arrival():
    from seaice.east_ports import FLEET

    rows = {r["voyage"]: r for r in read("web/data/yamal-duration.json")["rows"]}
    extra = read("web/data/ais-supplement.json")
    assert len({x["imo"] for x in extra}) == 4
    for x in extra:
        assert x["imo"] in FLEET and x["departure"][:7] == x["voyage"][:7]
        assert rows[x["voyage"]]["status"] == "missing"
        if "delivery" in x:
            assert x["departure"] < x["call"] < x["delivery"]
            assert "days" not in rows[x["voyage"]]

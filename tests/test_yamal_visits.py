from pathlib import Path
from runpy import run_path

visits = run_path(str(Path(__file__).resolve().parents[1] / "scripts/yamal_visits.py"))
match = visits["match"]
start = ["2026-10-09"]
origin = ["2026-10-08", "Sabetta", "RUS"]
call = ["2026-10-30", "Zhoushan", "CHN"]


def test_anchorage_is_not_a_destination():
    events = [origin, ["2026-10-23", "Anchorage", "KOR"]]
    assert match(start, events, []) is None
    row = match(start, [*events, call], [])
    assert row["days"] == 21
    assert row["country"] == "China"


def test_require_unique_link():
    assert match(start, [call], []) is None
    assert match(start + start, [origin, call], []) is None
    assert match(start, [origin, call], ["2026-10-25"]) is None
    for conflict in [
        ["2026-10-30", "Other", "CHN"],
        ["2026-10-14", "Sabetta", "RUS"],
        ["2026-10-12", "Chn-1967", "CHN"],
    ]:
        assert match(start, [origin, call, conflict], []) is None


def test_date_limits():
    assert match(start, [["2026-10-05", "Sabetta", "RUS"], call], []) is None
    assert match(start, [origin, ["2026-11-24", "Zhoushan", "CHN"]], []) is None
    assert (
        match(
            ["2026-11-01"],
            [["2026-10-31", "Sabetta", "RUS"], ["2026-12-01", "Zhoushan", "CHN"]],
            [],
        )
        is None
    )


def test_separate_visit_score():
    report = visits["read"]("web/data/yamal-visits.json")
    assert report["visits"] == 113 and report["ships"] == 16
    assert visits["duration"]["score"](report["matches"]) == report["score"]
    assert report["score"]["slow"] == 1 and report["detection"] == 0
    assert report["score"]["correct"] == report["score"]["baseline"] == 1
    assert visits["read"]("web/data/yamal-duration.json")["confirmed"]["n"] == 0


def test_daily_events_from_raw_visits():
    from collections import Counter

    raw = visits["read"]("data/yamal-visits.json")
    report = visits["read"]("web/data/yamal-visits.json")
    assert report["daily"] == Counter(day for calls in raw.values() for day, _, _ in calls)
    assert report["first"] == min(report["daily"]) == "2026-09-29"
    assert max(report["daily"]) < "2026-12-01"

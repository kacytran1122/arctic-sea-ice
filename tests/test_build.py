from datetime import date

from seaice.build import files_needed, fill_gaps
from seaice.daily import DayRow
from seaice.download import DailyFile


def row(day: int, final: bool = True) -> DayRow:
    return DayRow(date(2026, 6, day), False, 80.0, 90.0, 95.0, 60.0, final)


def file(day: int, final: bool = True) -> DailyFile:
    return DailyFile(date(2026, 6, day), f"https://x/{day}.nc", final)


def test_fetches_only_new_days():
    assert files_needed([row(1), row(2)], [file(1), file(2), file(3)]) == [file(3)]


def test_fetches_the_final_version_of_a_quick_day():
    assert files_needed([row(1, final=False)], [file(1, final=True)]) == [file(1)]


def test_does_not_fetch_a_quick_day_twice():
    assert files_needed([row(1, final=False)], [file(1, final=False)]) == []


def test_a_short_outage_becomes_blank_days():
    filled = fill_gaps([row(1), row(4)])
    assert [r.day.day for r in filled] == [1, 2, 3, 4]
    assert filled[1].kara is None and not filled[1].open and not filled[1].final


def test_a_blank_day_is_replaced_when_its_file_turns_up():
    filled = fill_gaps([row(1), row(3)])
    assert files_needed(filled, [file(2)]) == [file(2)]


def test_a_blank_day_is_filled_by_a_quick_file_too():
    filled = fill_gaps([row(1), row(3)])
    assert files_needed(filled, [file(2, final=False)]) == [file(2, final=False)]


def test_a_long_outage_is_left_blank_so_later_runs_still_work():
    filled = fill_gaps([row(1), row(20)])
    assert len(filled) == 20
    assert all(r.kara is None for r in filled[1:-1])

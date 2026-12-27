from dataclasses import replace
from datetime import date

import numpy as np

from seaice.daily import DayRow, merge, read_table, sea_mean, write_table

ROW = DayRow(date(2026, 6, 1), False, 80.5, 90.25, 95.0, 60.0, final=True)


def test_table_survives_a_round_trip(tmp_path):
    rows = [ROW, replace(ROW, day=date(2026, 6, 2), open=True, final=False)]
    write_table(rows, tmp_path / "daily.csv")
    assert read_table(tmp_path / "daily.csv") == rows


def test_final_data_replaces_quick_data():
    quick = replace(ROW, final=False, kara=70.0)
    assert merge([quick], [ROW]) == [ROW]


def test_quick_data_never_replaces_final_data():
    quick = replace(ROW, final=False, kara=70.0)
    assert merge([ROW], [quick]) == [ROW]


def test_newer_quick_data_replaces_older_quick_data():
    first = replace(ROW, final=False, kara=70.0)
    second = replace(ROW, final=False, kara=71.0)
    assert merge([first], [second]) == [second]


def test_merge_sorts_by_day():
    later = replace(ROW, day=date(2026, 6, 5))
    assert [r.day.day for r in merge([later], [ROW])] == [1, 5]


def test_sea_mean_ignores_missing_cells():
    ice = np.array([[10, 20, 255]], dtype=np.uint8)
    assert sea_mean(ice, np.array([[True, True, True]])) == 15.0


def test_sea_mean_is_empty_when_most_of_the_map_is_blank():
    ice = np.array([[10, 255, 255]], dtype=np.uint8)
    assert sea_mean(ice, np.array([[True, True, True]])) is None


def test_blank_days_survive_a_round_trip(tmp_path):
    blank = replace(ROW, kara=None, laptev=None, east_siberian=None, chukchi=None)
    write_table([blank], tmp_path / "daily.csv")
    assert read_table(tmp_path / "daily.csv") == [blank]

from datetime import date

import pytest

from seaice import download
from seaice.download import (
    DailyFile,
    fetch,
    merge_final_first,
    parse_daily_listing,
    parse_yearly_listing,
)

LISTING = """
<a href="sic_psn25_20261221_am2_v06r00.nc">sic_psn25_20261221_am2_v06r00.nc</a>
<a href="sic_psn25_20261220_F17_v06r00.nc">sic_psn25_20261220_F17_v06r00.nc</a>
<a href="readme.txt">readme.txt</a>
"""


def test_reads_days_from_a_folder_listing_in_order():
    lower = LISTING.replace("F17", "f17")
    files = parse_daily_listing(lower, "https://x/2026", final=True)
    assert [f.day for f in files] == [date(2026, 12, 20), date(2026, 12, 21)]
    assert files[1].url == "https://x/2026/sic_psn25_20261221_am2_v06r00.nc"


def test_reads_near_real_time_names():
    files = parse_daily_listing("sic_psn25_20261226_am2_icdr_v04r00.nc", "https://x", final=False)
    assert files[0].day == date(2026, 12, 26)


def test_reads_upper_case_satellite_codes():
    assert len(parse_daily_listing(LISTING, "https://x", final=True)) == 2


def test_yearly_listing_keeps_the_longest_file_for_a_year():
    html = (
        "sic_psn25_20260101-20260808_v06r00.nc sic_psn25_20260101-20261221_v06r00.nc "
        "sic_psn25_19790101-19791231_v06r00.nc"
    )
    assert parse_yearly_listing(html) == {
        1979: "sic_psn25_19790101-19791231_v06r00.nc",
        2026: "sic_psn25_20260101-20261221_v06r00.nc",
    }


def test_final_version_wins_over_the_quick_one():
    day = date(2026, 6, 1)
    merged = merge_final_first([DailyFile(day, "final", True)], [DailyFile(day, "fast", False)])
    assert [f.url for f in merged] == ["final"]


def test_failed_download_leaves_no_file_behind(tmp_path, monkeypatch):
    def refuse(*args, **kwargs):
        raise ConnectionError("no network")

    monkeypatch.setattr(download.urllib.request, "urlopen", refuse)
    with pytest.raises(RuntimeError, match="could not download"):
        fetch("https://x/file.nc", tmp_path / "file.nc")
    assert list(tmp_path.iterdir()) == []

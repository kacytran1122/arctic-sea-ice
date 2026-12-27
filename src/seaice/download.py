"""Fetches sea ice files from NSIDC. Free, no sign-in."""

import re
import shutil
import urllib.error
import urllib.request
from dataclasses import dataclass
from datetime import date
from pathlib import Path

BASE_URL = "https://noaadata.apps.nsidc.org/NOAA"
GRID_FILE = "G02202-ancillary-psn25-v06r00.nc"
GRID_URL = f"{BASE_URL}/G02202_V6/ancillary/{GRID_FILE}"
FINAL_DAILY_URL = f"{BASE_URL}/G02202_V6/north/daily"
FAST_DAILY_URL = f"{BASE_URL}/G10016_V4/north/daily"
FINAL_YEARLY_URL = f"{BASE_URL}/G02202_V6/north/aggregate"
TIMEOUT_SECONDS = 120
ATTEMPTS = 3

_DAILY_NAME = re.compile(r"sic_psn25_(\d{4})(\d{2})(\d{2})_[A-Za-z0-9]+_(?:icdr_)?v\d{2}r\d{2}\.nc")
_YEARLY_NAME = re.compile(r"sic_psn25_(\d{8})-(\d{8})_v\d{2}r\d{2}\.nc")


@dataclass(frozen=True)
class DailyFile:
    day: date
    url: str
    final: bool  # False for the quick near-real-time version


def parse_daily_listing(html: str, folder_url: str, final: bool) -> list[DailyFile]:
    names = {m.group(0): m for m in _DAILY_NAME.finditer(html)}
    return sorted(
        (
            DailyFile(date(int(m[1]), int(m[2]), int(m[3])), f"{folder_url}/{name}", final)
            for name, m in names.items()
        ),
        key=lambda f: f.day,
    )


def parse_yearly_listing(html: str) -> dict[int, str]:
    """Year to file name. When a year is listed twice, keep the file that ends latest."""
    best: dict[int, tuple[str, str]] = {}
    for m in _YEARLY_NAME.finditer(html):
        year, candidate = int(m[1][:4]), (m[2], m[0])
        best = {**best, year: max(best.get(year, candidate), candidate)}
    return {year: name for year, (_, name) in sorted(best.items())}


def merge_final_first(final: list[DailyFile], fast: list[DailyFile]) -> list[DailyFile]:
    """One file per day, the final version where it exists."""
    by_day = {f.day: f for f in fast} | {f.day: f for f in final}
    return [by_day[day] for day in sorted(by_day)]


def list_daily_files(year: int) -> list[DailyFile]:
    final_folder, fast_folder = f"{FINAL_DAILY_URL}/{year}", f"{FAST_DAILY_URL}/{year}"
    final = parse_daily_listing(_read_listing(final_folder), final_folder, final=True)
    fast = parse_daily_listing(_read_listing(fast_folder), fast_folder, final=False)
    return merge_final_first(final, fast)


def list_yearly_files() -> dict[int, str]:
    return parse_yearly_listing(_read_listing(FINAL_YEARLY_URL))


def _read_listing(url: str) -> str:
    """A folder's index page, or an empty page when the folder does not exist yet."""
    try:
        with urllib.request.urlopen(f"{url}/", timeout=TIMEOUT_SECONDS) as reply:
            return reply.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as error:
        if error.code == 404:
            return ""
        raise


def fetch(url: str, target: Path) -> Path:
    """Download once. A half-finished file never lands under the final name."""
    if target.exists():
        return target
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_suffix(".part")
    for attempt in range(1, ATTEMPTS + 1):
        try:
            with urllib.request.urlopen(url, timeout=TIMEOUT_SECONDS) as reply:
                with partial.open("wb") as out:
                    shutil.copyfileobj(reply, out)
            return partial.replace(target)
        except (urllib.error.URLError, TimeoutError, ConnectionError) as error:
            partial.unlink(missing_ok=True)
            if attempt == ATTEMPTS:
                raise RuntimeError(f"could not download {url}: {error}") from error
    raise AssertionError("unreachable")

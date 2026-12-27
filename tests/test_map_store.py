from datetime import date

from seaice import map_store
from seaice.download import DailyFile

MAPS = {"rows": 1, "columns": 1, "years": {"2025": {"day": "2025-09-15"}}, "latest": None}


def files(*days: date) -> list[DailyFile]:
    return [DailyFile(d, f"https://x/{d}.nc", True) for d in days]


def refreshed(monkeypatch, *days: date) -> dict:
    monkeypatch.setattr(map_store, "load_grid", lambda path: None)
    monkeypatch.setattr(map_store, "_map_of", lambda file, grid: {"day": file.day.isoformat()})
    return map_store.refresh(MAPS, files(*days))


def test_the_latest_day_is_replaced(monkeypatch):
    result = refreshed(monkeypatch, date(2026, 6, 1), date(2026, 6, 2))
    assert result["latest"] == {"day": "2026-06-02"}
    assert list(result["years"]) == ["2025"]


def test_a_new_september_map_is_added_and_old_ones_stay(monkeypatch):
    result = refreshed(monkeypatch, date(2026, 9, 15), date(2026, 9, 20))
    assert result["years"]["2026"] == {"day": "2026-09-15"}
    assert result["years"]["2025"] == {"day": "2025-09-15"}
    assert "2026" not in MAPS["years"]

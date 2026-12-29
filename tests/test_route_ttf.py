from datetime import datetime
from pathlib import Path
from runpy import run_path

ROOT = Path(__file__).resolve().parents[1]
s = run_path(str(ROOT / "scripts/route_ttf.py"))


def test_matched_sample_and_release_gates():
    import json

    panel, route = s["inputs"]()
    rows, history = s["replay"](panel, route)

    def saved(name):
        return json.loads((ROOT / "web/data" / (name + "-ttf.json")).read_text())

    assert len(rows) == 144
    assert s["old"]["summarize"](rows[:132]) == saved("route")
    assert s["old"]["summarize"](rows[132:]) == saved("route-2026")
    for r, b in zip(rows[:132], saved("extended")["rows"], strict=True):
        assert [r.get(k) for k in ("base", "actual", "n", "target", "through")] == [
            b.get(k) for k in ("base", "actual", "n", "target", "through")
        ]
    for r in rows:
        if "base" in r:
            assert (
                max(r[k] for k in ["priceDate", "iceDate", "priorDate", "through"])
                <= r["cutoff"]
                < r.get("known", "9999")
            )
            assert 0 <= r["cover"] <= 1
    jan = s["read"]("observatory/route-calls.json")["2027-01"]
    assert (
        s["issue_call"](panel, route, history, jan["target"], datetime.fromisoformat(jan["issued"]))
        == jan
    )


def test_future_ice_and_outcomes():
    panel, route = s["inputs"]()
    before = s["features"](panel, route, "2026-09")
    route["ice"]["2026-08"]["value"] = 0.55
    route["ttf"]["2026-09"]["value"] = 1000
    assert s["features"](panel, route, "2026-09") == before
    route["ice"]["2025-07"]["date"] = "2026-09-01"
    assert "gap" in s["features"](panel, route, "2026-09")


def test_archive_rejects_future():
    watch = run_path(str(ROOT / "scripts/watch_route.py"))
    assert (
        watch["latest"](
            "/Newsletter/20261223Newsletter.pdf /Newsletter/20270110Newsletter.pdf",
            datetime(2026, 12, 29),
        )
        == "20261223"
    )

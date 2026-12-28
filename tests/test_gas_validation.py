import json
import runpy
from datetime import date, timedelta

from seaice import paths

study = runpy.run_path(str(paths.ROOT / "scripts/gas_validation.py"))
report = json.loads((study["PUBLIC"] / "gas-validation.json").read_text())


def test_replay_and_matched_dates():
    rows = report["rows"]
    assert [r["target"] for r in rows] == [
        str(date(y, m, 7)) for y in range(1999, 2027) for m in (8, 9, 10)
    ]
    for r in rows:
        assert date.fromisoformat(r["target"]) - date.fromisoformat(r["issue"]) == timedelta(days=7)
        assert r["prediction"] == ((r["score"] + r["trend"] - r["normal"]) > 0)
    clean = [{k: r[k] for k in ("issue", "target", "trend", "normal")} for r in rows]
    assert study["evaluate"](clean) == report


def test_added_excludes_selected():
    rows = report["rows"]
    added = [r for r in rows if not "2018" <= r["target"][:4] <= "2025"]
    assert (
        study["summary"](added)
        == report["added"]
        == dict(n=60, hits=45, calendar=45, wins=1, losses=1)
    )
    assert report["selected"]["hits"] == 17
    low, high = report["checks"]["interval"]
    assert low < 0 < high and not report["checks"]["replicated"]

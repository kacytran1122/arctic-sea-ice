import json
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from runpy import run_path

import numpy as np
from sklearn.linear_model import Ridge

ROOT = Path(__file__).resolve().parents[1]
s = run_path(str(ROOT / "scripts/daily_ttf.py"))
day = timedelta(days=1)


def sample():
    start = date(2019, 1, 1)
    days = [start + day * i for i in range(500)]
    ledger = {str(d - 7 * day): [i % 43, 50, str(d - 8 * day)] for i, d in enumerate(days)}
    return days, ledger, [float(30 + i % 19) for i in range(500)]


def test_expanding_matches_direct_and_excludes_future():
    days, ledger, v = sample()
    x = s["inputs"](days, ledger)
    for h in s["HORIZONS"]:
        i, r = next(s["predict"](days, v, x, h))
        assert i == 399 + h
        for k, key in [(12, "base"), (13, "ice")]:
            labels = [1 if v[j + h] > v[j] else -1 for j in range(400)]
            model = Ridge(alpha=1).fit(np.array(x[:400])[:, 1:k], labels)
            assert bool(model.predict([x[i][1:k]])[0] > 0) == r[key]
        assert (i, r) == next(s["predict"](days, v[: i + 1] + [1000.0] * (499 - i), x, h))
    ledger[str(days[-1] - 7 * day)][2] = str(days[-1] - 6 * day)
    assert s["inputs"](days, ledger)[-1] is None


def test_lock_and_settle_once():
    days, ledger, v = sample()
    market = dict(zip(days, v, strict=True))
    report = {}
    now = datetime.combine(days[-1] + day, datetime.min.time(), UTC)
    refresh = s["refresh"]
    refresh(report, now, market, ledger)
    anchor = str(days[-1])
    frozen = json.dumps(report["calls"])
    for i in range(1, 16):
        market[days[-1] + i * day] = 60.0
    market[days[-1]] = 1.0
    refresh(report, now + 16 * day, market, ledger)
    assert report["blocked"] == 1 and not report["scores"][anchor]
    market[days[-1]] = v[-1]
    refresh(report, now + 16 * day, market, ledger)
    assert len(report["scores"][anchor]) == 4
    market[days[-1] + day] = 1.0
    refresh(report, now + 16 * day, market, ledger)
    assert report["scores"][anchor]["1"]["actual"]
    assert json.dumps(report["calls"]) == frozen


def test_saved_audit():
    rows = json.loads((ROOT / "data/daily-ttf-replay.json").read_text())
    summary = json.loads((ROOT / "web/data/daily-ttf.json").read_text())
    for h in ("1", "3", "7", "14"):
        assert all(r["origin"] < r["end"] <= "2026-12-28" and r["n"] >= 400 for r in rows[h])
        assert s["totals"](rows[h]) == {k: summary[h][k] for k in ("n", "ice", "base")}

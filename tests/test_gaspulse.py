import json
from datetime import UTC, date, datetime

import numpy as np

from gaspulse import sources, study


def test_twenty_paired_comparisons():
    audit = json.loads((study.ROOT / "data/gaspulse/replay.json").read_text())
    dashboard = json.loads((study.ROOT / "web/data/gaspulse.json").read_text())
    assert set(audit) == set(sources.KEYS)
    for k in sources.KEYS:
        for h in study.H:
            rows = audit[k][str(h)]
            score = dashboard[k][str(h)]
            assert len(rows) == score["n"] > 0
            assert all(
                "2025-07-01" <= d < r["end"] <= "2026-12-28" and r["n"] >= 160
                for d, r in rows.items()
            )
            for field in ("base", "signal"):
                assert sum(r[field] == r["actual"] for r in rows.values()) == score[field]


def synthetic():
    days = [date(2025, 1, 1) + i * sources.DAY for i in range(250)]
    return (
        days,
        np.array([float(i % 17 + 1) for i in range(250)]),
        {str(t): i % 7 for i, t in enumerate(days)},
    )


def test_only_settled_and_known_signals():
    days, v, x = synthetic()
    for h in study.H:
        d, row = next(study.pair(days, v, x, h))
        idx = days.index(date.fromisoformat(d))
        assert row["n"] == idx - h + 1
        _, prospective = next(study.pair(days[: idx + 1], v[: idx + 1], x, h, True))
        assert prospective == {k: row[k] for k in ("base", "signal", "n")}
        assert not list(study.pair(days, v, {}, h, True))


def test_freeze_and_settlement():
    days, v, x = synthetic()
    features = {k: x for k in sources.KEYS}
    market = dict(zip(days, v, strict=True))
    report = dict(calls={}, scores={})
    now = datetime.combine(days[-1] + sources.DAY, datetime.min.time(), UTC)
    study.update(report, market, features, now)
    frozen = json.dumps(report["calls"])
    stamp = str(days[-1])
    assert len(report["calls"][stamp]["signals"]) == 5
    x[stamp] = 999
    study.update(report, market, features, now)
    assert json.dumps(report["calls"]) == frozen
    for i in range(1, 8):
        market[days[-1] + sources.DAY * i] = 50.0
    study.update(report, market, features, now + 9 * sources.DAY)
    assert all(report["scores"][stamp][str(h)]["actual"] for h in (1, 3, 7))
    assert "14" not in report["scores"][stamp]
    assert json.dumps(report["calls"]) == frozen


def test_source_cutoffs():
    d = date(2026, 7, 14)
    values = {str(d - i * sources.DAY): [1e6 * i, "2026-07-13"] for i in range(2, 16)}
    assert sources.pipeline(values, d) == -7
    values[str(d - 3 * sources.DAY)][1] = "2026-07-14"
    assert sources.pipeline(values, d) is None
    assert sources.average({str(d - i * sources.DAY): 1 for i in range(5)}, d, 3) is None
    assert sources.inside(23.40, 70.68, sources.META["areas"][1])

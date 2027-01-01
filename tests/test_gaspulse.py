import json
from datetime import UTC, date, datetime

import numpy as np

from gaspulse import sources, study


def test_paired_comparisons():
    audit = json.loads((study.ROOT / "data/gaspulse/replay.json").read_text())
    dashboard = json.loads((study.ROOT / "web/data/gaspulse.json").read_text())
    assert set(audit) == set(sources.KEYS) | {"all"}
    for k in audit:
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
    assert len(report["calls"][stamp]["signals"]) == 6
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


def test_combined_matches_direct_fit_without_future_rows():
    from sklearn.linear_model import Ridge
    from sklearn.preprocessing import StandardScaler

    days, prices, x = synthetic()
    features = {k: {d: v ** (j + 1) for d, v in x.items()} for j, k in enumerate(sources.KEYS)}
    del features["wind"][str(days[30])]
    joint = study.combined(features)
    assert str(days[30]) not in joint
    for h in study.H:
        stamp, row = next(study.pair(days, prices, joint, h, width=5))
        i = days.index(date.fromisoformat(stamp))
        idx = [j for j in range(i - h + 1) if str(days[j]) in joint]
        assert len(idx) == row["n"]

        # Recreate the calendar columns without using the joint fitting code.
        def design(j):
            t = days[j]
            a = 2 * np.pi * t.timetuple().tm_yday / 365.25
            return [
                np.sin(a),
                np.cos(a),
                np.sin(2 * a),
                np.cos(2 * a),
                *[int(t.weekday() == z) for z in range(7)],
            ]

        cal = np.array([design(j) for j in idx + [i]])
        raw = np.array([joint[str(days[j])] for j in idx + [i]])
        scaled = StandardScaler().fit(raw[:-1]).transform(raw)
        y = [1 if prices[j + h] > prices[j] else -1 for j in idx]
        for name, mat in [("base", cal), ("signal", np.column_stack([cal, scaled]))]:
            assert bool(Ridge().fit(mat[:-1], y).predict(mat[-1:])[0] > 0) == row[name]
        _, live = next(study.pair(days[: i + 1], prices[: i + 1], joint, h, True, width=5))
        assert all(row[k] == live[k] for k in live)


def test_combined_live_requires_every_input_and_does_not_replace_single_calls():
    days, v, x = synthetic()
    features = {k: x.copy() for k in sources.KEYS}
    stamp = str(days[-1])
    del features["pipe"][stamp]
    now = datetime.combine(days[-1] + sources.DAY, datetime.min.time(), UTC)
    market = dict(zip(days, v, strict=True))
    report = dict(calls={}, scores={})
    study.update(report, market, features, now)
    signals = report["calls"][stamp]["signals"]
    assert "all" not in signals
    original = json.dumps(signals["wind"])
    features["pipe"][stamp] = 0
    study.update(report, market, features, now + sources.DAY)
    assert "all" not in signals
    study.update(report, market, features, now)
    assert len(signals["all"]["calls"]) == 4
    assert original == json.dumps(signals["wind"])


def test_combined_curve():
    rows = json.loads((study.ROOT / "data/gaspulse/replay.json").read_text())["all"]
    results = json.loads((study.ROOT / "web/data/gaspulse.json").read_text())["all"]
    for h, calls in rows.items():
        curve = results[h]["curve"]
        assert len(curve) == len(calls)
        assert [r["end"] for r in calls.values()] == [d for d, _, _ in curve]
        assert curve[-1][2] == results[h]["base"]
        assert curve[-1][1] == results[h]["signal"] - results[h]["base"]

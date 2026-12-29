import json
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

import pytest

from gaspulse import study
from seaice.monitor import verify_gaspulse

ROOT = Path(__file__).resolve().parents[1]


def test_reconcile_scorecard():
    card = json.loads((ROOT / "web/data/selector.json").read_text())
    rows = json.loads((ROOT / "data/gaspulse/adaptive.json").read_text())
    picks = json.loads((ROOT / "data/gaspulse/selector.json").read_text())
    days = sorted(rows)
    assert rows.keys() == picks.keys()
    assert Counter(p["choice"] for p in picks.values()) == card["choices"]
    names = ["base", "fixed", "adaptive", "hits"]

    def totals(group):
        scores = Counter()
        for day in group:
            row = rows[day]
            for name, prediction in zip(
                names, [row["base"], row["fixed"], row["signal"], picks[day]["signal"]], strict=True
            ):
                scores[name] += int(prediction == row["actual"])
        return dict(scores, n=len(group))

    score = totals(days)
    assert score == {k: card[k] for k in score}
    for field, key in [("years", lambda d: d[:4]), ("states", lambda d: rows[d]["state"])]:
        assert card[field] == {
            v: totals([d for d in days if key(d) == v]) for v in {key(d) for d in days}
        }
    assert len(card["curve"]) == len(days) - 251
    for i, window in enumerate(card["curve"]):
        sample = days[i : i + 252]
        counts = totals(sample)
        assert window == [sample[0], sample[-1], *[counts[name] for name in names]]
    assert sum(w[-1] > w[3] for w in card["curve"]) == card["wins"] == 372
    assert sum(w[-1] == w[3] for w in card["curve"]) == card["ties"] == 114
    assert sum(w[-1] / 252 > 0.588 for w in card["curve"]) == card["above"][-1] == 466


def test_failed_refresh(monkeypatch, tmp_path):
    path = tmp_path / "report.json"
    stamp = "2026-12-20T09:17:00+00:00"
    path.write_text(json.dumps(dict(checked=stamp, failed=False)))
    monkeypatch.setattr(study, "LIVE", path)

    def fail(_):
        raise ValueError

    monkeypatch.setitem(study.daily, "fetch", fail)
    study.monitor()
    report = json.loads(path.read_text())
    assert report["failed"] and report["lastSuccess"] == stamp


def test_public_ledger():
    now = datetime(2026, 12, 29, 9, 17, tzinfo=UTC)
    good = dict(checked=now.isoformat(), close="2026-12-28")
    verify_gaspulse(good, good, now)
    with pytest.raises(ValueError):
        verify_gaspulse({}, good, now)
    for change in [
        dict(failed=True),
        dict(lastSuccess="2026-12-28T19:17:00+00:00"),
        dict(close="2026-12-30"),
        dict(matchedFailed=True),
        dict(paperFailed=True),
        dict(matched={"2026-12-21": dict(progress=6, result={"actual": True})}),
    ]:
        bad = good | change
        with pytest.raises(ValueError):
            verify_gaspulse(bad, bad, now)

import json
from datetime import date

from gaspulse import agent
from gaspulse import fundamentals as f
from gaspulse.extended import score


def test_coverage_and_replay():
    audit = json.loads(f.AUDIT.read_text())
    benchmark = json.loads(agent.AUDIT.read_text())
    card = json.loads(f.CARD.read_text())
    rules = f.generate(json.loads(f.INPUTS.read_text()))
    assert len(next(iter(rules.values()))) == 24
    assert all(card[k] == v for k, v in score(audit["rows"], True).items())
    for d, r in audit["rows"].items():
        search = audit["searches"][d[:7]]
        assert search["day"] <= d
        assert len(r["votes"]) == 4
        assert r["base"] == benchmark[d]["votes"]["return21"]
        assert r["actual"] == benchmark[d]["actual"]
        assert r["votes"] == f.predict(rules, d, search["selected"])["votes"]
        assert r["signal"] == (sum(r["votes"].values()) >= 3)


def test_arrival_requires_two_absent_days():
    start = date(2026, 1, 1)
    data = [[42, str(start + i * f.DAY), 23.6, 70.683] for i in (2, 3, 5, 8)]
    arrivals = f.detections(
        [(start, start + 9 * f.DAY, dict(success=True, data=data))], {2026: {42}}
    )
    assert list(arrivals.values()) == [1, 0, 0, 0, 0, 0, 1]
    assert start not in arrivals


def test_lags_and_gaps():
    d = date(2026, 9, 1)
    window = {d - i * f.DAY: 1 for i in range(3, 10)}
    args = ([d], {str(d): 2}, {"2026-06": 3, "2026-07": 4}, window, {})
    assert f.inputs(*args, window)[str(d)] == dict(Storage=3, Heating=119, Pipeline=2, LNG=7)
    assert f.inputs(*args, {}) == {}


def test_selection_only_uses_training_dates():
    history = json.loads(f.INPUTS.read_text())
    rules = f.generate(history)
    training = [(k, True) for k in list(rules)[:100]]
    selected = f.select(rules, training)
    assert len(selected) == 4
    for k in list(rules)[100:]:
        for name in rules[k]:
            rules[k][name] = not rules[k][name]
    assert f.select(rules, training) == selected

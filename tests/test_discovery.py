import json
from datetime import UTC, datetime

import numpy as np

from gaspulse import discovery as d
from gaspulse import study
from gaspulse.extended import score


def test_discovery_ties_and_zero_motion():
    prices = np.ones(700)
    rules = d.generate(prices)
    assert len(rules) == 120
    assert not any(v.any() for v in rules.values())
    assert d.search(rules, prices, 699) == {
        "Drift 3 above 5": 504,
        "Volatility 3 above 5": 504,
        "Breadth 3 above 5": 504,
    }


def test_no_future_prices_or_unsettled_training():
    prices = np.exp(np.random.default_rng(1).normal(size=700))
    rules = d.generate(prices)
    selected = d.search(rules, prices, 600)
    clipped = d.generate(prices[:601])
    assert selected == d.search(clipped, prices[:601], 600)
    assert d.vote(rules, selected, 600) == d.vote(clipped, selected, 600)
    for k, hits in selected.items():
        assert hits == sum(
            bool(rules[k][i]) == bool(prices[i + 7] > prices[i]) for i in range(90, 594)
        )


def test_discovery_replay():
    audit = json.loads(d.AUDIT.read_text())
    card = json.loads(d.CARD.read_text())
    assert len(audit["searches"]) == 60
    assert all(card[k] == v for k, v in score(audit["rows"], True).items())
    prior = json.loads(d.agent.AUDIT.read_text())
    for stamp, r in audit["rows"].items():
        month = audit["searches"][stamp[:7]]
        assert month["day"] <= stamp
        assert r["votes"].keys() == month["selected"].keys()
        assert len({k.split()[0] for k in r["votes"]}) == 3
        assert r["signal"] == (sum(r["votes"].values()) >= 2)
        assert r["base"] == prior[stamp]["votes"]["return21"]


def test_lock_once_and_refresh_monthly():
    report = {"calls": {}}
    market = {study.END - i * study.DAY: float(i + 1) for i in reversed(range(700))}
    for offset in (0, 1, 7):
        day = study.END + offset * study.DAY
        market[day] = 1.0
        now = datetime.combine(day + study.DAY, datetime.min.time(), UTC)
        signals = {"agent": {"votes": {"return21": True}}}
        report["calls"][str(day)] = {"anchor": study.daily["fingerprint"](1.0), "signals": signals}
        d.lock(report, market, now.replace(hour=12))
        assert "discovery" not in signals
        d.lock(report, market, now)
        first = json.dumps(signals["discovery"])
        assert signals["discovery"]["searched"] == str(day if offset == 7 else study.END)
        assert signals["discovery"]["base"]
        d.lock(report, market, now.replace(hour=1))
        assert first == json.dumps(signals["discovery"])

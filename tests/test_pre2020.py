import json
from datetime import date, timedelta

import numpy as np
import pytest

from gaspulse import pre2020


def test_only_past_observations_drive_decisions():
    rng = np.random.default_rng(81)
    days = [date(2018, 1, 1) + timedelta(days=i) for i in range(731)]
    days = [d for d in days if d.weekday() < 5]
    market = dict(zip(days, 30 + rng.normal(size=len(days)), strict=True))
    first = pre2020.decisions(market)
    cutoff = days[390]
    assert min(first) == str(days[273])
    assert max(r["end"] for r in first.values()) < "2020"
    changed = pre2020.decisions({d: v if d <= cutoff else 60 - v / 2 for d, v in market.items()})
    for day, r in first.items():
        if day <= str(cutoff):
            for k in ("base", "fixed", "signal", "switch", "estimate", "state"):
                assert changed[day][k] == r[k]


def test_earlier_results():
    card = json.loads(pre2020.CARD.read_text())
    for name, n, unique in [("ice", 232, 2), ("nymex", 245, 3)]:
        sample = card[name]
        assert sample["n"] == n and sample["unique"] == unique
        assert sample["different"][1] == 0 and max(sample["net"]) < 0
        for i, net in enumerate(sample["net"]):
            assert sample["net"][1] - net == pytest.approx(sample["gap"][i], abs=0.0011)
            assert sample["ci"][0][i] <= 0 <= sample["ci"][1][i]
    with pytest.raises(ValueError, match="ICE source changed"):
        pre2020.ice_prices(b"wrong input")

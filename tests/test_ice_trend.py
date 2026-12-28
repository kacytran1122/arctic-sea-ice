import json
from datetime import date, timedelta
from runpy import run_path

import pytest

from seaice import paths
from seaice.daily import DayRow


@pytest.fixture
def model(monkeypatch):
    monkeypatch.syspath_prepend(str(paths.ROOT / "scripts"))
    return run_path(str(paths.ROOT / "scripts/ice_trend_test.py"))


def test_only_trailing_maps(model):
    d = date(2020, 12, 31)
    rows = {
        d - timedelta(days=i): DayRow(d - timedelta(days=i), i == 0, 40 - i, 20, 30, 50, True)
        for i in range(-2, 15)
    }
    target = date(2021, 1, 3)
    x = model["features"](rows, d, target)
    assert x[:10] == [3, 2020, 1, 1 / 3, 1 / 7, 1 / 14, 40, 3, 7, 14]
    assert len(x) == 22
    del rows[d + timedelta(days=1)]
    assert model["features"](rows, d, target) == x
    del rows[d - timedelta(days=14)]
    assert model["features"](rows, d, target) is None


def test_train_before_issue_year(model):
    dates = [
        date(1999, 12, 31),
        date(2000, 1, 1),
        date(2019, 12, 24),
        date(2019, 12, 25),
        date(2020, 1, 1),
    ]
    assert model["training"](2020, dict.fromkeys(dates, [1])) == dates[1:3]


def test_same_targets_and_valid_counts(model):
    old = json.loads(model["OUTPUT"].read_text())
    new = json.loads(model["DEST"].read_text())
    assert new["years"].keys() == old.keys()
    for y, groups in old.items():
        for g, leads in groups.items():
            for lead, a in leads.items():
                b = new["years"][y][g][lead]
                for field in ("n", "opens", "days", "repeatErrors"):
                    assert a[field] == b[field]
                assert 0 <= b["hits"] <= b["opens"]
                assert 0 <= b["falseOpens"] <= b["n"] - b["opens"]
                assert 0 <= b["squaredError"] <= b["n"]
    assert new["ranges"] == model["intervals"](old, new["years"])

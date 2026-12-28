import json
from datetime import date, timedelta
from runpy import run_path

import numpy as np
import pytest

from seaice import paths

api = run_path(str(paths.ROOT / "scripts/monthly_signal.py"))


def test_month_direction_and_cutoff():
    prices = {f"{y}-07": {"gas_asia": 10, "gas_europe": 5} for y in range(2010, 2016)}
    for y in range(2010, 2016):
        prices[f"{y}-08"] = {"gas_asia": 11 if y < 2013 else 10, "gas_europe": 6}
    assert api["calendar"](prices, "gas_asia", 2015, 8)
    assert not api["up"](prices, "gas_asia", 2015, 8)
    assert not api["up"](prices, "gas_gap", 2011, 8)
    assert api["calls"](np.array([1, 0, -1]), -1, np.array([True, True, False])).tolist() == [
        False,
        True,
        True,
    ]


def test_whole_year_pairs_and_criteria():
    actual = np.array([[True, False, True], [False, True, False]])
    result = api["compare"](actual, actual, ~actual, np.array([[0, 1], [1, 0]]), True)
    assert result == dict(n=6, hits=6, calendar=0, p=0.5, halves=[3, 3])
    assert api["qualifies"](dict(result, adjusted=0.04))
    assert not api["qualifies"](dict(result, adjusted=0.05))
    assert not api["qualifies"](dict(result, adjusted=0.04, halves=[2, 0]))
    with pytest.raises(ValueError):
        api["compare"](actual[:1], actual, actual, [], True)


def test_fixed_history_window():
    d = date(2025, 8, 1)
    history = {
        date(y, 8, 1) + timedelta(days=n): y < 2005 or y >= 2025
        for y in range(2003, 2026)
        for n in range(-8, 9)
    }
    assert api["normal"](history, date(2025, 7, 31), d) == pytest.approx(1 / 302)


def test_dashboard_audit():
    data = json.loads((paths.SITE_DATA.parent / "monthly-signal.json").read_text())
    assert len(data["ice"]) == 192
    for row in data["ice"]:
        assert (date.fromisoformat(row["target"]) - date.fromisoformat(row["issue"])).days == row[
            "lead"
        ]
    results = data["results"]
    assert len({(r["market"], r["model"], r["lead"]) for r in results}) == 40
    for r in results:
        assert r["n"] == (2026 - r["start"]) * 3
        assert sum(r["halves"]) == r["hits"] - r["calendar"]
        assert 0 <= r["p"] <= r["adjusted"] <= 1
        assert r["passes"] == api["qualifies"](r)


def test_independent_price_direction_counts():
    import csv

    with paths.PRICES.open() as source:
        levels = {r["month"]: r for r in csv.DictReader(source)}
    data = json.loads((paths.SITE_DATA.parent / "monthly-signal.json").read_text())
    for r in data["results"]:

        def value(key, market=r["market"]):
            row = levels[key]
            if market == "gas_gap":
                return float(row["gas_asia"]) / float(row["gas_europe"])
            return float(row[market])

        hits = baseline = 0
        for x in data["ice"]:
            y = int(x["issue"][:4])
            if y < r["start"] or x["lead"] != r["lead"]:
                continue
            before = x["issue"][4:7]
            after = x["target"][4:7]
            moves = [value(str(j) + after) > value(str(j) + before) for j in range(y - 5, y + 1)]
            calendar_call = sum(moves[:-1]) >= 3
            prediction = x[r["model"]]
            upward = (
                prediction > x["normal"]
                if r["market"] == "gas_europe"
                else prediction < x["normal"]
            )
            if prediction == x["normal"]:
                upward = calendar_call
            hits += upward == moves[-1]
            baseline += calendar_call == moves[-1]
        assert (hits, baseline) == (r["hits"], r["calendar"])

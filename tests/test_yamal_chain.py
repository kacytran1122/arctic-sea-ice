import csv
import json
from pathlib import Path
from runpy import run_path

import pytest

ROOT = Path(__file__).resolve().parents[1]
study = run_path(str(ROOT / "scripts/yamal_chain.py"))


def test_conditions_are_local_and_strict():
    check = study["checks"]
    base = [10] * 7
    assert check(base, base) == [None] * 6
    assert check(base, [9, 9, 11, 9, 9, 11, 9]) == [True] * 6
    assert check(base, [10, 10, 11, 10, 9, 10, 9]) == [None, None, False, None, False, True]


def test_duplicate_exports():
    row = dict(
        IMO="123",
        voyage="export",
        start_date="2020-06-03",
        from_terminal="Yamal LNG Terminal",
        to_country="China",
    )
    with pytest.raises(ValueError, match="123"):
        study["destinations"]([row, row])


def test_published_chain():
    data = json.loads((ROOT / "web/data/yamal-chain.json").read_text())
    with (ROOT / "data/daily.csv").open() as f:
        sat = study["ice"](list(csv.DictReader(f)))
    assert [r["year"] for r in data] == list(range(2020, 2026))
    for r in data:
        assert r["opening"] == [sat[i][1] for i in (r["year"] - 1, r["year"])]
        a, b = zip(*(r[k] for k in ("ice", "opening", "asia", "europe", "imports")), strict=True)
        assert study["checks"]((*a, 0, 0), (*b, r["ttf"], r["spread"])) == r["hits"]
    assert [
        (c.count(True), 6 - c.count(None)) for c in zip(*(r["hits"] for r in data), strict=True)
    ] == [(2, 4), (2, 3), (1, 3), (2, 3), (2, 3), (1, 3)]

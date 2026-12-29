import json
from pathlib import Path
from runpy import run_path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
study = run_path(str(ROOT / "scripts/monthly_chain.py"))
data = json.loads((ROOT / "web/data/monthly-chain.json").read_text())
months = data["months"]


def test_coverage_and_accounting():
    assert [r["month"] for r in months] == study["MONTHS"]
    assert all("asia" not in r and "total" not in r for r in months[:12])
    assert sum(r["rebuilt"] for r in months) == 22
    assert sum(r["total"] for r in months[12:72]) == 1027
    assert all(r["total"] == r["asia"] + r["europe"] for r in months[12:72])
    assert [sum(r[k] for r in months[72:]) for k in ("asia", "europe", "total")] == [38, 203, 270]
    assert months[77]["asia"] == 1
    with pytest.raises(ValueError):
        study["run"](months[1:])


def test_fixed_effects_and_scale():
    rng = np.random.default_rng(12)
    panel = []
    for m in study["MONTHS"]:
        x, z = rng.normal(size=2)
        y = 2 * x + 3 * z + int(m[:4]) - 2019 + int(m[5:]) ** 2
        panel.append(dict(month=m, x=x, total=z, y=y))
    assert study["fit"](panel, "x", "y", -10) == [-20] * 3
    with pytest.raises(ValueError):
        study["fit"](panel, "total", "y", 1)


def test_supply_estimates():
    for panel, x, scale, total, expected in [
        (months[12:], "asia", 1, "total", data["steps"][6]),
        (months[12:72], "asian_volume", 100000, "volume", data["volume"]),
    ]:
        fitted = study["fit"](panel, x, "imports", scale, total)
        np.testing.assert_allclose(fitted, expected, atol=0.0001)
        assert fitted[1] < 0 < fitted[2]

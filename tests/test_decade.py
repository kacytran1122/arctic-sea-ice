from itertools import product
from runpy import run_path

from seaice.paths import ROOT

module = run_path(str(ROOT / "scripts/decade.py"))


def test_summer_swaps():
    for changes in [[0, 0, 0, 1], [1, 1, -2, 0], [-3, 0], [0], [1, 2, 3]]:
        swaps = [
            sum(sign * x for sign, x in zip(s, changes, strict=True))
            for s in product([-1, 1], repeat=len(changes))
        ]
        assert module["chance"](changes) == sum(x >= sum(changes) for x in swaps) / len(swaps)


def test_locked_audit():
    out = module["run"]()
    assert out == module["read"](ROOT / "web/public/decade.json")
    original, eu, uk = out["results"]
    assert original["changed"] == 1 and original["p"] == 0.5
    assert [r["year"] for r in eu["yearly"]] == [
        y for y in range(2014, 2027) if y not in (2019, 2020)
    ]
    assert len(uk["yearly"]) == 23
    assert out["outside"]["n"] == 21
    assert all(r["adjusted"] == 1 for r in out["results"])

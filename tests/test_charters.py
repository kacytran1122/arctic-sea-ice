import json
import runpy

from seaice import paths

study = runpy.run_path(str(paths.ROOT / "scripts/charters.py"))


def test_months_and_archive():
    months = study["directions"]()
    assert len(months) == 21
    assert months["2021-08"] is False
    assert months["2021-10"] is True
    old = json.loads((study["PUBLIC"] / "lng.json").read_text())
    assert all(months[key] == values[0] for key, values in old["months"].items())


def test_frozen_comparisons():
    report = study["replay"]()
    assert json.loads((study["PUBLIC"] / "charters.json").read_text()) == report
    assert (report["up"], report["flatDown"], report["baseline"]) == (12, 9, 12)
    assert [r["hits"] for r in report["results"]] == [11, 10, 11, 11, 11, 9, 11, 10]
    for row in report["results"]:
        assert row["hits"] == sum(
            a == b for a, b in zip(row["calls"], report["months"].values(), strict=True)
        )
        assert not row["flag"]
        assert row["adjusted"] >= row["p"]

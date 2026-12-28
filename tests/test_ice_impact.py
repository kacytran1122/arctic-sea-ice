from runpy import run_path

from seaice.paths import ROOT

study = run_path(str(ROOT / "scripts/ice_impact.py"))


def test_replay():
    results = study["run"]()
    published = study["read"](ROOT / "web/public/ice-impact.json")
    # Extra Trees probabilities vary across CPU builds. The registered endpoint
    # is the sign. Check every decision exactly, including near zero.
    for replay in (results, published):
        for row in replay["duration"]["rows"]:
            anomaly = row.pop("anomaly")
            assert -1 <= anomaly <= 1
            assert row["ice"] == (anomaly < 0)
    assert results == published
    assert [(r["hits"], r["base"], len(r["rows"])) for r in results.values()] == [
        (35, 42, 59),
        (10, 11, 21),
        (8, 17, 27),
        (15, 14, 27),
        (1, 4, 6),
    ]
    for k, r in results.items():
        assert r["hits"] - r["base"] == r["wins"] - r["losses"]
        if k != "cost":
            assert r["adjusted"] == 1
    voyage = results["duration"]
    assert (voyage["detected"], voyage["slow"], voyage["falseAlarms"]) == (15, 17, 22)
    assert sum(r["days"] <= 1 for r in voyage["rows"]) == 3
    for k in ("asia", "us"):
        for row in results[k]["rows"]:
            assert row["actual"] == (row["levels"][1] > row["levels"][0])
    assert results["charter"]["rows"][-1]["actual"]


def test_reference_excludes_future_and_unmatched():
    compare = study["comparable"]
    target = dict(day="2024-08-01", country="Japan", days=11)
    refs = [dict(target, day=f"{y}-08-01", days=y - 2000) for y in (2020, 2021, 2022)]
    noise = [
        target,
        dict(target, day="2023-06-01"),
        dict(target, day="2025-08-01"),
        dict(target, day="2022-07-30", country="China"),
        dict(target, day="2023-08-01", days=500),
    ]
    assert compare(target, refs + noise) == 21
    assert compare(target, refs[1:] + noise) is None

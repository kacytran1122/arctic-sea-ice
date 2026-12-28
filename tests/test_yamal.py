import json
import runpy

from seaice import paths

study = runpy.run_path(str(paths.ROOT / "scripts/yamal_test.py"))


def test_year_blocks_and_missing():
    score = study["score"]
    unique = [bool(i & bit) for i in range(7) for bit in (1, 2, 4)]
    perfect = score(unique, unique)
    assert perfect["p"] == 1 / 5040
    assert (perfect["early"], perfect["late"]) == (9, 12)
    assert score([True] * 21, unique)["p"] == 1
    assert score(unique, None) == dict(n=0, p=1.0)


def test_frozen_report():
    source = json.loads(study["DIRECTIONS"].read_text())
    report = json.loads((study["PUBLIC"] / "yamal.json").read_text())
    results = study["evaluate"](source)
    assert report == dict(**source, results=results)
    assert len({(r["market"], r["model"], r["lead"]) for r in results}) == 48
    for r in results:
        if r["n"]:
            assert r["hits"] == r["early"] + r["late"]
            assert r["up"] == sum(source["directions"][r["market"]])
        else:
            assert not r["passes"]


def test_forecasts_precede_market_months():
    public = study["PUBLIC"]
    report = json.loads((public / "yamal.json").read_text())
    ice = json.loads((public / "monthly-signal.json").read_text())["ice"]
    for r in report["results"]:
        if not r["n"]:
            continue
        forecasts = sorted(
            (f for f in ice if f["lead"] == r["lead"] and f["issue"] >= "2019"),
            key=lambda f: f["target"],
        )
        assert [f["target"][:7] for f in forecasts] == report["months"]
        assert all(f["issue"][:7] < f["target"][:7] for f in forecasts)
        expected = [
            f[r["model"]] <= f["normal"]
            if r["market"] == "tonnes"
            else f[r["model"]] >= f["normal"]
            for f in forecasts
        ]
        actual = report["directions"][r["market"]]
        assert r["hits"] == sum(a == b for a, b in zip(expected, actual, strict=True))

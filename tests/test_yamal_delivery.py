from pathlib import Path
from runpy import run_path

import pytest

module = run_path(str(Path(__file__).resolve().parents[1] / "scripts/yamal_delivery.py"))
read = module["read"]


def test_delivery_replay_is_separate_and_reproducible():
    result = module["build"]()
    archived = read("web/data/yamal-delivery.json")
    # The frozen tree fit differs across builds. Verify the decision for each
    # fit and require every other field (including scores) to agree exactly.
    for report in (result, archived):
        for row in report["matches"]:
            probability = row.pop("probability")
            assert 0 <= probability <= 1
            assert row["alarm"] == (probability < row["normal"])
    assert result == archived
    assert result["eligible"] == 34 and len(result["unmatched"]) == 33
    assert result["detection"] is None
    assert result["score"]["falseAlarms"] == 1
    assert result["score"]["correct"] == 0 and result["score"]["baseline"] == 1
    (case,) = result["matches"]
    assert case["days"] == 18 and case["usual"] == 21.5 and not case["slow"]
    original = read("web/data/yamal-duration.json")["rows"]
    assert {case["voyage"], *result["unmatched"]} == {
        r["voyage"] for r in original if r["status"] == "missing"
    }


@pytest.mark.parametrize(
    "change",
    [
        {"delivery": "2026-10-25"},
        {"reviewedSameCargo": False},
        {"terminal": ""},
        {"call": "2026-11-14"},
    ],
)
def test_unverified_delivery_rejected(change):
    row = next(r for r in read("web/data/ais-supplement.json") if "delivery" in r)
    with pytest.raises(ValueError):
        module["interval"](row | change, [])

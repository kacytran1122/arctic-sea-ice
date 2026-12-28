import json
import runpy

import numpy as np

from seaice import paths

study = runpy.run_path(str(paths.ROOT / "scripts/gas_models.py"))


def test_no_issue_month_price_or_later_inputs():
    _, y, x, targets = study["inputs"]()
    for t in targets:
        altered = y.copy()
        altered[t - 1 :] = 999
        changed = x.copy()
        changed[t + 1 :] = 999
        for ice in [False, True]:
            features = study["features"]
            np.testing.assert_array_equal(
                features(y, x, t, ice), features(altered, changed, t, ice)
            )
            obj = study["chronos_input"](altered, changed, t, ice)
            np.testing.assert_array_equal(obj["target"], y[: t - 1].astype("float32"))
            if ice:
                np.testing.assert_array_equal(
                    obj["future_covariates"]["ice"], x[t - 1 : t + 1].astype("float32")
                )
            else:
                assert set(obj) == {"target"}


def test_paired_scores():
    d = json.loads((paths.SITE_DATA.parent / "gas-models.json").read_text())
    months, y, x, targets = study["inputs"]()
    assert len(targets) == 69 and d["baseline"] == 45
    forecasts = {
        (r["name"], ice): np.array(r[key]["calls"], dtype=float)
        for r in d["results"]
        for ice, key in [(False, "plain"), (True, "ice")]
    }
    assert study["evaluate"](months, y, targets, forecasts) == d
    assert [r["extra"]["gain"] for r in d["results"]] == [4, 4, 6]
    assert not any(r["passes"] for r in d["results"])

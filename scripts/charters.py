"""Seven-year direction test, registered in docs/charters.md."""

import json
from itertools import permutations

import numpy as np

from seaice import paths
from seaice.price_links import holm

PUBLIC = paths.SITE_DATA.parent
# GECF November 2023, PDF page 52, Figure 94. July through October
# y coordinates in PDF points. Series in chronological legend order.
HEIGHTS = {
    2019: [393.84, 395.88, 398.88, 415.44],
    2020: [388.24, 390.48, 395.52, 401.28],
    2021: [398.4, 398.16, 397.32, 419.28],
    2022: [391.44, 393.24, 412.44, 473.52],
    2023: [396.84, 404.4, 423.23, 411.36],
}
YEARS = list(range(2019, 2026))


def directions():
    months = {
        f"{y}-{m:02}": b > a
        for y, h in HEIGHTS.items()
        for m, (a, b) in enumerate(zip(h[:-1], h[1:], strict=True), 8)
    }
    prior = json.loads((PUBLIC / "lng.json").read_text())["months"]
    months.update({key: row[0] for key, row in prior.items()})
    assert list(months) == [f"{y}-{m:02}" for y in YEARS for m in (8, 9, 10)]
    return months


def replay():
    months = directions()
    actual = np.array(list(months.values())).reshape(7, 3)
    shuffled = actual[np.array(list(permutations(range(7))))]
    ice = json.loads((PUBLIC / "monthly-signal.json").read_text())["ice"]
    lookup = {(r["issue"], r["lead"]): r for r in ice}
    up = int(actual.sum())
    baseline = max(up, 21 - up)
    results = []
    for lead in (1, 3, 7, 14):
        rows = [lookup[f"{y}-{day}", lead] for y in YEARS for day in ("07-31", "08-31", "09-30")]
        assert [r["target"][:7] for r in rows] == list(months)
        for model in ("original", "trend"):
            calls = [r[model] <= r["normal"] for r in rows]
            pred = np.array(calls).reshape(7, 3)
            annual = (pred == actual).sum(axis=1).tolist()
            hits = sum(annual)
            p = float(((pred == shuffled).sum(axis=(1, 2)) >= hits).mean())
            results.append(dict(model=model, lead=lead, calls=calls, annual=annual, hits=hits, p=p))
    for r, adj in zip(results, holm([r["p"] for r in results]), strict=True):
        r.update(adjusted=adj, flag=r["hits"] > baseline and adj < 0.05)
    return dict(
        years=YEARS, months=months, up=up, flatDown=21 - up, baseline=baseline, results=results
    )


if __name__ == "__main__":
    (PUBLIC / "charters.json").write_text(json.dumps(replay(), indent=1) + "\n")

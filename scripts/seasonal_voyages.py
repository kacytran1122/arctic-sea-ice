"""Calendar benchmarks for the locked vessel study. See docs/seasonal-voyages.md."""

import json
from itertools import permutations

import numpy as np

from seaice import paths
from seaice.price_links import holm

PUBLIC = paths.SITE_DATA.parent
ORDERS = np.array(list(permutations(range(5))))


def calendar(actual, held_out=False):
    calls = []
    for i in range(0 if held_out else 1, len(actual)):
        history = np.delete(actual, i, axis=0) if held_out else actual[:i]
        calls.append(history.sum(axis=0) * 2 > len(history))
    return np.array(calls)


def replay():
    source = json.loads((PUBLIC / "vessels.json").read_text())
    targets = source["targets"]
    assert targets == [f"{y}-{m:02}" for y in range(2020, 2025) for m in (8, 9, 10)]
    panels = {}
    rows = []
    for measure in ("share", "departures"):
        models = [r for r in source["results"] if r["measure"] == measure]
        actual = (np.array(models[0]["calls"]) == models[0]["correct"]).reshape(5, 3)
        seasonal = calendar(actual)
        correct = seasonal == actual[1:]
        base = int(correct.sum())
        context = calendar(actual, True) == actual
        panels[measure] = dict(
            seasonal=seasonal.flatten().tolist(),
            correct=correct.flatten().tolist(),
            hits=base,
            heldOutHits=int(context.sum()),
            results=[],
        )
        for model in models:
            calls = np.array(model["calls"]).reshape(5, 3)
            assert (calls == actual).flatten().tolist() == model["correct"]
            right = calls[1:] == actual[1:]
            hits = int(right.sum())
            null = (calls[ORDERS][:, 1:] == actual[1:]).sum(axis=(1, 2)) - base
            count = int((null >= hits - base).sum())
            r = dict(
                model=model["model"],
                lead=model["lead"],
                hits=hits,
                correct=right.flatten().tolist(),
                gain=hits - base,
                wins=int((right & ~correct).sum()),
                losses=int((~right & correct).sum()),
                allHits=model["hits"],
                asGood=count,
                p=count / len(ORDERS),
            )
            rows.append(r)
            panels[measure]["results"].append(r)
    for r, p in zip(rows, holm([r["p"] for r in rows]), strict=True):
        r.update(adjusted=p, flag=p < 0.05 and r["gain"] > 0)
    return dict(targets=targets[3:], panels=panels)


if __name__ == "__main__":
    (PUBLIC / "seasonal-voyages.json").write_text(json.dumps(replay(), indent=1) + "\n")

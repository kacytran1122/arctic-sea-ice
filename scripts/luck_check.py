"""How often would shuffled ice data beat the trend line by as much as the real data did?

Added after the main test was run, as an extra check. It does not decide anything.
Run: uv run python scripts/luck_check.py
"""

import json
import os

for name in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ.setdefault(name, "1")  # one thread per worker, or the workers fight for cores

from concurrent.futures import ProcessPoolExecutor  # noqa: E402

import numpy as np  # noqa: E402

from seaice import paths  # noqa: E402
from seaice.daily import read_table  # noqa: E402
from seaice.evaluate import TEST_YEARS  # noqa: E402
from seaice.forecast import (  # noqa: E402
    FIRST_TRAINING_YEAR,
    ISSUE_DATES,
    distance_from_trend,
    forecast_from_distances,
    ice_inputs,
    season_trend,
)
from seaice.season import all_seasons  # noqa: E402

WORKERS = 4
SHUFFLES_PER_WORKER = 250
RECENT_YEARS = 6


def yearly_gain(distances, open_days) -> np.ndarray:
    return np.array(
        [
            abs(season_trend(open_days, y) - open_days[y])
            - abs(forecast_from_distances(distances, open_days, y) - open_days[y])
            for y in TEST_YEARS
        ]
    )


def shuffled_gains(job) -> list[float]:
    distances, open_days, seed = job
    rng = np.random.default_rng(seed)
    years = list(distances)
    return [
        float(
            yearly_gain(
                {y: distances[years[k]] for y, k in zip(years, order, strict=True)}, open_days
            ).mean()
        )
        for order in (rng.permutation(len(years)) for _ in range(SHUFFLES_PER_WORKER))
    ]


def main() -> None:
    rows = read_table(paths.DAILY_TABLE)
    open_days = {s.year: float(s.open_days) for s in all_seasons(rows) if s.year <= TEST_YEARS[-1]}
    result = {}
    with ProcessPoolExecutor(WORKERS) as pool:
        for issue in ISSUE_DATES:
            inputs = ice_inputs(rows, issue)
            years = range(FIRST_TRAINING_YEAR, TEST_YEARS[-1] + 1)
            distances = {y: distance_from_trend(inputs, y) for y in years}
            real = yearly_gain(distances, open_days)
            jobs = [(distances, open_days, seed) for seed in range(WORKERS)]
            shuffled = np.concatenate(list(pool.map(shuffled_gains, jobs)))
            result[issue.name] = {
                "gain": round(float(real.mean()), 2),
                "gainBeforeRecent": round(float(real[:-RECENT_YEARS].mean()), 2),
                "gainRecent": round(float(real[-RECENT_YEARS:].mean()), 2),
                "recentFrom": TEST_YEARS[-RECENT_YEARS],
                "shuffles": len(shuffled),
                "shuffledAsGoodPercent": round(100 * float((shuffled >= real.mean()).mean()), 1),
            }
    # The page shows these only while it forecasts this same season.
    text = json.dumps({"target": TEST_YEARS[-1] + 1, "checks": result}, indent=2)
    paths.LUCK_CHECK.write_text(text + "\n")
    print(text)


if __name__ == "__main__":
    main()

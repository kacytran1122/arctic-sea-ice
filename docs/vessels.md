# Yamal LNG movements and destination mix

Registered before joining the data to forecasts. We checked coverage,
duplicates and destination labels and knew the earlier CHNL results.
Exploratory, with five annual blocks. Do not tune or merge the sources.

Source: Chuanlong Zhou, [LNG-T3](https://doi.org/10.5281/zenodo.19571058),
CC BY 4.0. Adapt LNG_tanker_voyage.csv into monthly counts. Use all
export rows from Yamal LNG Terminal, all confidence scores. Count each
voyage once by start_date, requiring unique IMO and start_date. Use
July–October 2020–24. Stop if a month is missing. AIS reconstructions
can omit or misclassify voyages. A voyage is not a unique ship or a
confirmed complete Northern Sea Route transit.

Two targets, matching the prior CHNL definitions as closely as possible:

* recorded monthly departures
* fraction of departures whose recorded destination is China, Hong Kong,
  Taiwan, Japan or South Korea (all observed Asian destinations).
  This is a diversion proxy only. Intended destinations, actual changes
  to bookings, transshipments and cargo volumes cannot be inferred.

Use monthly-signal.json at 5eafc5a, original and trend, 1/3/7/14 days.
July 31, August 31 and September 30 ice probabilities at or above the
stored normal predict an increase for both targets in the next calendar
month versus the preceding month. Otherwise predict flat/down. Score
15 calls per model, lead and target. Show annual scores and both
constant guesses. Compare to the stronger constant in hindsight.

For each of 16 combinations, permute all 120 whole outcome year orders
keeping months together. Count the fraction with hits at least as high
as observed. Require strictly beating the baseline and Holm-adjusted
p below .05 across 16 for a flag. With 120 orders the smallest possible
first adjusted p is 16/120, so this is descriptive only. Changing coverage
and market regimes limit exchangeability. No investment returns tested.

## Reproduce

Download [LNG_tanker_voyage.csv](https://zenodo.org/records/19571058/files/LNG_tanker_voyage.csv)
from record 19571058. Run `uv run python scripts/vessels.py LNG_tanker_voyage.csv`
to print the panel for comparison with data/yamal-voyages.json. Run
`uv run python scripts/vessels.py` to rebuild web/public/vessels.json from it.
In the download, calls are true for predicted increases, and correct
indicates hits in target month order.

## Findings

The original model scored 11/15 for departures and 12/15 for Asia share at
all four leads. Ice trend scored 10, 9, 10, 8 and 11, 10, 11, 9 respectively.
Both baselines scored 10/15. All adjusted probabilities were 1.
The five departure direction sequences are identical, so shuffling years
cannot distinguish forecast skill from ordinary seasonality. The best
Asia-share result has an unadjusted probability of 0.20. These are weak
results. The reconstructed series differs from the independent CHNL
counts, including in the overlap year. Do not splice them.

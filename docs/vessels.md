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

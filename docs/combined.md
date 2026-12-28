# Does Arctic ice add information to the calendar?

Registered before computing blends. Lock inputs at 27d2fa1. Existing
standalone scores are known, including the 80% result. This follow-up
is exploratory. Do not fit weights or try alternate rules.

## Frozen hypothesis and rule

Can above-normal route opening odds predict the following month's
freight or gas direction better than the usual seasonal pattern?
Test Yamal movements separately as the proposed mechanism.
These tests measure directional accuracy, not causality, profits or a
new forecast of the season's first opening date.

Keep the July 31, August 31 and September 30 forecasts in monthly-signal.json
for 1, 3, 7 and 14 days. For each target month (Aug–Oct), calendar score
C = (prior rises minus prior flat/down months) / prior observations of
that calendar month. Calendar predicts up if C > 0. Ice score I is the
forecast open probability minus its archived normal, multiplied by the
direction sign below. Both scores range from −1 to +1. Predict up when
C + I > 0. Exact ties keep the calendar call. Apply once per model and
once with the mean of the two ice scores. This is a heuristic, not a
calibrated probability. No thresholds or weights estimated on outcomes.

* [Freight and gas](monthly-signal.md) use the same five preceding
  years and data/prices.csv. US deep-sea freight and bulk activity proxy
  2010–25 (−), European gas (+), Asian LNG (−), Asia/Europe ratio (−)
  2018–25. Same revised data, no current or future prices as features.
* [LNG spot charters](charters.md) use charters.json (−), 2020–25 with
  all earlier years since 2019 as history.
* [Voyages](seasonal-voyages.md) use vessels.json, departures and Asia
  share (+), 2021–24 with all earlier years since 2020 as history.

## Evaluation

Report hits, paired gains and early/late half differences on identical
dates. Preserve actuals and calendar. Shuffle ice years as blocks within
each scored period, recomputing blends. Count gains at least as high as
observed. Enumerate all orders for 4, 6 and 8 years. Use 100,000 shared
16-year orders (NumPy default_rng 20261228, row-wise argsort of uniforms,
add one to numerator and denominator). Holm across all 96 comparisons.
Require adjusted p < .05, over 50% correct and strictly positive gains
in both halves. Year exchangeability is uncertain, samples are short and
the two ice forecasts share inputs. Do not count leads as independent
evidence. Historical observations may have been revised.

## Replication and results

Run `uv run python scripts/combined.py` to regenerate web/public/combined.json.
Of 72 market comparisons and 24 voyage comparisons, none passed.
The 7-day ice trend blend scored 17/24 for European gas against 11/24.
Its adjusted p was 0.571. This example was selected after comparison.
The dual-model blend scored 26/48 against 20/48 for US freight at each
lead, but lagged the bulk proxy calendar at every lead. On Asia share,
the dual blend added one hit at 1, 3 and 7 days and tied at 14 days.
All departures comparisons tied the calendar. Identical scores across
leads do not constitute independent replication.

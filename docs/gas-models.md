# Can free forecasting models improve European gas direction?

Registered before scoring. Freeze inputs at 7c97e6f. Earlier gas outcomes
and the existing calendar and ice studies are known. No variant search.
This is exploratory historical replay. Chronos pretraining overlap cannot
be excluded. Results are neither live nor trading returns.

## Common panel

Score all August–October 2004–2026 targets (69 calls) against the archived
IMF monthly EU gas series [PNGASEUUSDM](https://fred.stlouisfed.org/series/PNGASEUUSDM).
Start the monthly model panel February 1999 (first month issued in 1999,
after the 20-year ice warmup). Use at least five years before testing.
Target y[t] = log(price[t]/price[t-1]). Positive predicts up, otherwise
flat/down. Issue on the last day of t-1. Only gas through t-2 is an input
because t-1 is not yet published. Assume t-2 is available, using revised
history. Calendar predicts up when 3+ of the last five same-month
changes rose. Stop on gaps.

Ice input x[t] = the seven-day trend opening probability minus normal,
as in [the previous study](gas-validation.md), now computed at every
month-end using the issue year's training cutoff and the same lags.
Require the 84 overlapping anomalies to match within 1e-10. No future
observations of ice. Fit each specification once with and once without x.

## Frozen models

* [Chronos-2](https://huggingface.co/amazon/chronos-2) via
  [chronos-forecasting](https://github.com/amazon-science/chronos-forecasting)
  2.3.2, revision 915ec4364a8c2ad819c5cbfaf17fb092943969b0.
  CPU float32, zero-shot, independent series, no cross-learning. Full y
  history through t-2. Forecast two steps and take the median at step two.
  With ice supply x history and x[t-1], x[t] as known covariates.
* [scikit-learn](https://github.com/scikit-learn/scikit-learn) 1.10.0
  Ridge(alpha=1) after training-only standardization and RandomForestRegressor
  (128 trees, min_samples_leaf=5, random_state=20261228, otherwise defaults).
  Refit expanding windows from Feb 2000 through t-2. Features y lags 2, 3,
  6 and 12 plus sine/cosine of calendar month at annual frequency.
  Ice version adds x[t] and x[t-1]. Same features at each historical origin.

## Checks

Score direction and paired differences on identical dates. Report all six
comparisons with calendar and three with the corresponding no-ice model.
For each difference, resample whole summers together with replacement
100,000 times using NumPy default_rng 20261228, 23 years per draw.
Use two-sided percentile intervals with Bonferroni family coverage of 95%
over nine comparisons. Require positive lower bounds against both comparators
to claim incremental ice skill. Approximate intervals assume exchangeable
years, can be unstable with sparse differences and do not correct pretraining
leakage or previous research selection. No additional periods or models.

## Reproduction

Use the project's locked environment for the ice reconstruction. From
the repository root run `uv run python scripts/gas_inputs.py` and compare
stdout to data/gas-ice.json. The 84 earlier forecasts match. To replay
the price models, put config.json and model.safetensors from the pinned
Hugging Face revision in a separate local directory. The weights have
SHA-256 ddcda3c7508bf2528087723e98a20707cc04b7f370ae275a9fd88078ddba4f42.
Use a separate Python 3.12 environment with chronos-forecasting 2.3.2,
torch 2.16.0, transformers 4.57.6, scikit-learn 1.10.0 and NumPy 2.5.5.
Run `python scripts/gas_models.py /path/to/local/weights` to regenerate
web/public/gas-models.json. True means up in the monthly call arrays.
No inference runs on the site. The deployed page reads static scores.

## Results

| Model | Gas only | Gas with ice | Net change |
|---|---:|---:|---:|
| Chronos-2 | 33/69 | 37/69 | +4 |
| Ridge | 32/69 | 36/69 | +4 |
| Random forest | 31/69 | 37/69 | +6 |

The seasonal majority scored 45/69. All ice gains have intervals crossing
zero. None of the models passed. These scores are specific to the monthly
direction target and the stated gas publication lag.

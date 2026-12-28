# Does the European gas result repeat?

Registered before scoring additional years. Freeze 75d1cbe. We know the
[combined study](combined.md) and selected its seven-day ice trend plus
seasonality result, 17/24 vs 11/24, adjusted p 0.571 across 96 tests.
Older observations have been available to the project. This retrospective
check is not a blind or prospective experiment.

## Locked replay

One specification only. Rebuild the same 128-tree model and 75/25
persistence blend, two-day observation lag, eight-day finalization and
20-year normal from [the original replay](monthly-signal.md). Start in 1999,
the first year with 20 preceding calendar years of satellite observations
(beginning October 1978). Skip incomplete training examples as before.
Stop if any issue is missing or the 2010–25 probabilities fail to match
the published ones within 1e-10. Use the archived monthly IMF European
gas series PNGASEUUSDM, not futures prices. Each July, August and September
month-end predict the direction of the next monthly average vs this month.
Use the same previous five years of same-month changes, ice anomaly,
tie handling and benchmark as the combined study. Never fit on future data.
Check the selected period's hits and calendar score before reporting.

## Scoring

* Primary extension 1999–2017, 57 calls. This tests transfer to an earlier
  gas market before the Yamal LNG era. It cannot isolate that project's effect.
* Keep 2018–25 as selected, and 2026 as a separate three-call descriptive
  replay with final observations. Show all added years and all years as
  descriptive totals only. No new lead, threshold, model or window search.
* Report paired wins and losses vs calendar. For the primary period
  permute whole ice years 100,000 times (NumPy default_rng 20261228,
  argsort uniform rows), preserving month, prices and calendar. Recompute
  the combined rule each time. Report (1 + count at least as good)/100001.
  Report a paired percentile 95% interval for accuracy gain by resampling
  summers with replacement 100,000 times, independent seed 20261229.
  Require positive gain, p below .05 and lower interval above zero to
  call the result replicated. Year exchangeability and independence can
  fail with changing regimes. Revised data, not a trading or profit test.

## Results

Run `uv run python scripts/gas_validation.py` at the frozen input revision
with this script present to reproduce web/public/gas-validation.json.
Each row's target is the ice forecast day. The gas outcome covers its
calendar month. True means a rise. Prices come from the
[IMF series via FRED](https://fred.stlouisfed.org/series/PNGASEUUSDM).

| Period | Calendar + ice | Calendar | Corrected | Introduced |
|---|---:|---:|---:|---:|
| 1999–2017 | 42/57 | 42/57 | 1 | 1 |
| 2018–25, selected | 17/24 | 11/24 | 6 | 0 |
| 2026 | 3/3 | 3/3 | 0 | 0 |
| Added years only | 45/60 | 45/60 | 1 | 1 |
| All | 62/84 | 56/84 | 7 | 1 |

No replication. The entire net gain comes from the selected period.
On earlier summers the one-sided permutation p was 0.6283. The paired
interval was −5.3 to +5.3 percentage points. Only two calls changed.
The result is compatible with luck. It cannot rule out a newer regime.

## Algorithm and evaluation review

* [Forecasting: Principles and Practice](https://otexts.com/fpp3/tscv.html),
  [sktime evaluation](https://github.com/sktime/sktime/blob/main/sktime/forecasting/model_evaluation/_functions.py)
  and [AutoGluon FEV](https://github.com/autogluon/fev) informed the rolling
  cutoffs and matched dates. Refit the original model using prior observations.
* [arch resampling and multiple comparison tools](https://github.com/bashtage/arch/blob/main/arch/bootstrap/multiple_comparison.py)
  illustrate dependence-aware inference. Here we keep three months
  together and resample entire summers with NumPy. This preserves within-year
  dependence but cannot fix shifts between years.
* [GIFT-Eval](https://huggingface.co/datasets/Salesforce/GiftEval),
  [Chronos datasets](https://huggingface.co/datasets/autogluon/chronos_datasets)
  and [Chronos-2](https://huggingface.co/amazon/chronos-2) highlight the need
  to check pretraining overlap. Trying a pretrained forecaster would change
  the question. No third-party model was run.
* [StatsForecast](https://github.com/Nixtla/statsforecast) offers classical
  alternatives such as seasonal naive and automatic ARIMA. Any future
  comparison should reserve new observations before selecting a model.

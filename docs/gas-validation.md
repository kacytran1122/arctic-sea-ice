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

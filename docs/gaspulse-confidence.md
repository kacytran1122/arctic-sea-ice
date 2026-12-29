# Price benchmark with conditional overrides

Frozen before scoring. All prior model results, including the regime study, are known. This is a follow-up on the same history. Do not tune or retry rules after scoring.

Forecast whether TTF=F closes strictly higher after seven observed trading sessions. Use the existing 21-session return expert by default. Consider the existing four-indicator fundamentals forecast only when it disagrees. Keep the [four market regimes](gaspulse-regime.md) unchanged.

At each close, scan earlier paired disagreements in that regime from newest to oldest. Require settlement by the current close. Keep nonoverlapping outcomes only (each older settlement no later than the next retained origin), up to 60. Require at least 12 observations and a lower endpoint above 50% for the two-sided 95% Wilson interval (z = 1.96) on the share won by fundamentals. Switch only if both tests pass. This conservative screening rule estimates historical relative performance. It cannot assign a 95% probability of a correct forecast. Dependence and adaptive selection limit interpretation.

Replay the 1,046 matched [regime decisions](../data/gaspulse/regime.json) in order. Report accuracy, switches, errors corrected and introduced, and paired accuracy gain against always using the price model on identical dates. Use the [existing block procedure](gaspulse-five-years.md) with 21 observations per block, 10,000 replicates and seed 20261229. No evidence of improvement unless accuracy exceeds 57.2% and the paired 95% lower bound exceeds zero. Identical predictions yield no evidence. Archive revisions and the early LNG schedule proxy remain limitations.

Live selection uses the historical seed and observed settled live disagreements only. Save both directions, decision and evidence during the existing issue window, without replacing a forecast. If fundamentals are missing retain price, flag the fallback and exclude it from learning. Respect the existing price revision check. Score each issued call once using the shared target. Display running results separately. Evaluate the first 252 issued live forecasts once all have settled using the same paired interval and thresholds. The primary hypothesis is whether switching improves on price. Exceeding the fixed historical target is a separate performance requirement. A single correct forecast cannot validate either. No claim about causation or profitability.

## Findings

The conditional model and benchmark each classified 597/1,046 outcomes correctly (57.1%). They disagreed with each other zero times. The price and fundamentals components disagreed 472 times, with sufficient history on 307 dates. The largest qualifying-sample lower bound was 37.5%, below the 50% threshold. No overrides occurred, so the mechanically zero paired difference provides no evidence about the effect of switching.

The 57.2% figure was the rounded rate for 601/1,051 before requiring fundamentals coverage. The matched comparison excludes five dates. The [decision archive](../data/gaspulse/confidence.json) and [dashboard summary](../web/data/confidence.json) are reproducible offline via `uv run pytest tests/test_confidence.py`. The [prospective ledger](../data/observatory/gaspulse.json) stores the outcome separately from each sealed decision. The December 28 reference revision prevented issuing a new forecast for that date.

# Historical accuracy filter

Registered before evaluating the filter. Earlier models and performance on the same archive are known. This is exploratory. No retuning or alternative cutoffs after scoring.

Keep the 21-session price expert's seven-session direction. Ignore the magnitude of its score. At each forecast close, find up to 126 most recent settled price forecasts with the same predicted direction and the same [return and volatility regime](gaspulse-regime.md). Include outcomes ending today. Include all eligible price forecasts, even where this filter abstained. Estimate the hit rate as (correct + 10) / (count + 20), shrinking small samples toward 50%. Issue only with at least 30 observations and an estimate of 60% or higher. Otherwise abstain. This is a historical estimate, not a guaranteed probability. Do not flip direction or use future outcomes.

Use 2021 for initialization. Reconstruct regimes from the archived daily TTF=F history, verifying each saved price target. Score the same 1,246 origins and 995 overlapping windows of 252 opportunities as the [strength filter](gaspulse-selective.md). Count only issued calls in accuracy, and all opportunities for coverage. Windows without forecasts cannot pass and have undefined accuracy. Report windows below 30 issues. Require strictly above 57.2% in all 995 windows for consistency. Report the earlier filter and unfiltered results alongside the new rule. Compare mean estimated and observed hit rates on issued forecasts. Use the existing full-timeline, 21-origin circular block intervals with 10,000 draws and seed 20261229. No independence assumption across rolling windows. The confidence estimates may be miscalibrated because outcomes overlap and markets change.

Forward tracking uses the same frozen policy and archived history plus subsequent settled live decisions, retaining the underlying price forecast even for abstentions. Require an unchanged reference price, the original issue window and a locked price forecast. Never issue retrospectively or score an abstention. Keep previous research and live ledgers intact.

## Replay results

| Filter | Correct | Coverage | Windows above 57.2% |
| --- | ---: | ---: | ---: |
| Historical accuracy | 209/345 (60.6%) | 27.7% | 564/995 |
| Signal strength | 133/253 (52.6%) | 20.3% | 480/995 |
| None | 705/1,246 (56.6%) | 100% | 407/995 |

The historical filter missed the consistency criterion in 431 windows. It abstained 901 times. Its mean estimate of 70.1% exceeded observed accuracy by 9.5 percentage points. The block bootstrap gave a 95% interval of 48.1% to 71.3% for accuracy and −5.8 to +12.4 percentage points for the difference from the all-date model. The comparison measures selection across dates. Directions on issued dates are identical. Of 995 windows, 343 had fewer than 30 forecasts. Even the latest 100% result represents only two calls.

Run `uv run pytest tests/test_accuracy.py` to replay decisions and check all window counts against [the archive](../data/gaspulse/accuracy.json). To verify from the original Yahoo TTF=F response, load the frozen input with `study.daily["prices"](path.read_bytes(), study.END + study.DAY)` and pass it to `gaspulse.accuracy.evaluate`. A refreshed price history may contain revisions. The scheduled monitor writes forward decisions under `signals.accuracy` and checks the seven-session outcome separately.

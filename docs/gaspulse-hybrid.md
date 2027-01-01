# Price and fundamentals ensemble

Registered before the combined backtest. Prior benchmark and component results are known. Historical analysis is exploratory. Keep the earlier forecasts and models unchanged. No parameter search, retries for better scores or automatic promotion.

## Specification

Use the [six price experts](gaspulse-agent.md) and the [four fundamental series](gaspulse-fundamentals.md) on complete TTF origins from June 2021. Use the experts' archived out-of-sample decisions (+1 for higher, −1 otherwise), including the 21-session return model. For each physical series use the current value minus its value 21 complete observations earlier. These inputs reflect changes in EU gas storage, Berlin heating degree days, changes in the Dornum flow indicator and changes in LNG carrier activity at Melkøya. Preserve all source lags and gaps. Revised archives and the switch from estimated arrivals to terminal AIS detections limit historical inference.

At every close fit expanding Ridge regression to +1 for a strict increase after seven observed trading sessions and −1 otherwise. Require 100 complete settled training examples. Use training means and population standard deviations (one if constant), an unpenalized intercept and fixed penalty 100. Predict an increase only for a positive score. The primary model includes all ten features. A diagnostic control fits the identical model with only the six price features to isolate incremental information. No selection between them. Never train on an outcome settling after the forecast origin. Missing data exclude origins without changing the trading calendar.

Evaluate on the 1,046 dates in the fundamentals replay, checking all outcomes against the frozen price ledger. Compare to the 21-session return expert on those exact dates. Report both comparisons, annual accuracy, agreement and correct versus incorrect changes to benchmark decisions. Use the [paired block intervals](gaspulse-five-years.md) with 21 observations per block, 10,000 replicates and seed 20261229. Require accuracy strictly above 57.2% and the lower 95% bound for improvement over the matched benchmark above zero. Incremental evidence also requires a positive lower bound over the diagnostic control. No profitability test.

Live forecasts use the existing issue and settlement windows, preserving the six locked price decisions and four physical observations for each new origin. Freeze the ensemble, control and benchmark together and score separately from the historical sample. Skip incomplete origins. Never backfill missed forecasts.

## Results

| Model | Correct out of 1,046 | Directional accuracy |
|---|---:|---:|
| 21-session return | 597 | 57.1% |
| Price ensemble | 571 | 54.6% |
| Combined model | 554 | 53.0% |
| Fundamentals | 551 | 52.7% |

The combined forecast differed from the benchmark 191 times, correcting 74 errors and introducing 117. Its paired difference was −4.1 percentage points (95% interval −8.6 to +0.1). Relative to the price ensemble, adding fundamentals reduced observed accuracy by 1.6 points (−5.3 to +1.7). Neither comparison establishes an improvement. The original 57.2% benchmark included five dates excluded for vessel coverage. The matched benchmark remains the reference for live evaluation.

The [forecast archive](../data/gaspulse/hybrid.json) and [scorecard](../web/data/hybrid.json) reproduce from existing inputs without network access. Run `uv run pytest tests/test_hybrid.py` to verify the replay, independent model fits, outcome cutoff and issue protection. The [live ledger](../data/observatory/gaspulse.json) stores the combined model, price control and benchmark under each eligible close. A 7-session outcome is shared by all models issued for that close.

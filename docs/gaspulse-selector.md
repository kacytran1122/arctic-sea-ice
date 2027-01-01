# Can switching beat 58.8%?

Registered before scoring. Keep all three [archived forecasts](gaspulse-adaptive.md) and the same seven-session target. The competing results and the 50% to below 55% band are known. No tuning or retries. This is a retrospective experiment on revised data. We cannot reconstruct each publication vintage or historical contract check.

Use only earlier disagreements whose seventh close has occurred by the forecast close. Score each model over the 40 most recent such dates. Give two points per correct call in the current 21-session trend and volatility state, one in other states. Take the highest score. Break ties in order fixed, original, adaptive. Use fixed until 12 disagreements have settled. Where all agree, log consensus and keep that direction. Always learn from all three models. No future correctness or year-end totals enter selection.

Score all 1,751 dates in 2020–26, by year and market state, and all 1,500 overlapping windows of 252 dates. Compare to each model on the same dates and count windows strictly above 58.8%. The main test is paired improvement over the exact fixed score of 1,030/1,751. Use the existing paired 21-date circular block intervals with 10,000 draws and seed 20261229. Require the lower bound of the 95% gain interval above zero for a convincing gain. Report choices on disagreements and changes versus fixed.

Use a separate live log. Require all three recorded forecasts, no subsequent closes, the original fingerprint and the next-day 06:00–12:00 UTC issue window. Include today's still-open forecast. Never replace a call. Learn from the same frozen archive plus settled live comparisons. Use the matched close and suspension policy. Only compare models on shared dates.

## Results

| Policy | Correct | Accuracy | Windows above 58.8% |
| --- | ---: | ---: | ---: |
| Fixed | 1,030 | 58.8% | 502 |
| Adaptive | 1,028 | 58.7% | 494 |
| Switch | 1,022 | 58.4% | 466 |
| Original | 1,016 | 58.0% | 451 |

All three agreed on 1,379 of 1,751 dates. On the other 372, the selector chose fixed 223 times, original 98 times and adaptive 51 times. Switching changed 140 fixed directions. It corrected 66 and lost 74. Across 1,500 windows, switching beat fixed 372 times, tied 114 times and lost 1,014 times.

The selector's 95% accuracy interval was 53.3–63.4%. The paired 95% range for switching minus fixed was −3.0 to +2.3 percentage points. The result did not meet the criterion for an improvement. Compare on fresh live outcomes before drawing conclusions.

Run `uv run pytest tests/test_selector.py` to check [each decision](../data/gaspulse/selector.json) and [each window](../web/data/selector.json). The live selector is stored separately by reference date. An expected first check uses the day after the estimated seventh close at 03:17 UTC. Scheduling delays or a contract mismatch can postpone scoring.

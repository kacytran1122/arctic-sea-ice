# Selective seven-session TTF forecasts

Frozen before computing any filtered results. The unfiltered archive is known. One policy, no selection of thresholds after seeing results. Preserve all prior calls and tests as research comparators.

Use the existing 21-session return expert and calendar Ridge fit, with exactly the same price history and training rules. The confidence proxy is the absolute unthresholded Ridge score. This measures signal strength, not a calibrated probability. Use the latest 252 earlier scores with outcomes settled by the origin, starting with 2021 origins, minimum 160. Compute their 75th percentile (linear interpolation). Issue the price direction only when strength strictly exceeds this cutoff and the existing conditional model agrees. Otherwise abstain. Missing or revised reference prices, missing model inputs and missed issue windows are unavailable, not abstentions.

Replay all 1,246 archived 2022–26 origins, checking directions and settlements against the frozen expert ledger. Use every one of the [995 original rolling windows](gaspulse-checkpoint.md) of 252 opportunities. Do not compress time by dropping abstentions. Score accuracy on issued forecasts only. Report sample counts, coverage, pooled and latest accuracy, range, frequency above 57.2%, and all-session price accuracy. Empty windows have undefined accuracy and cannot pass. Consistency means all 995 windows clear 57.2%. Also report windows with fewer than 30 issued calls. Use a circular 21-origin block bootstrap of the full timeline, seed 20261229, 10,000 draws, recomputing filtered accuracy and its difference from all-session accuracy within each draw. Report percentile 95% intervals, omitting undefined draws. Predictions equal the price model on issued dates. This tests selectivity rather than a different direction. Overlapping windows are descriptive. No profitability claim.

For live decisions use the same archived score history, adding the later eligible price model scores as their outcomes settle. Preserve the existing issue and price-revision checks. Record issued or abstained status only once per eligible close. An abstention contains no directional prediction and never earns a hit. Unavailable dates remain separate. Keep previous model outputs and the 252-call checkpoint under research comparisons. Report the selective live score separately, including coverage, pending calls and settlement progress. No paid services.

## Result

The filter issued 253 forecasts and abstained 993 times (20.3% coverage). It classified 133 directions correctly (52.6%, 95% interval 39.5% to 65.2%). All-date accuracy was 705/1,246 (56.6%). The difference was −4.0 percentage points (95% interval −14.8 to +6.9). The 57.2% target came from a narrower 1,051-date sample. It is not the observed rate on all dates.

The filter exceeded 57.2% in 480/995 windows (48.2%) versus 407/995 without filtering. Accuracy ranged from 20% to 84%, with at least 32 issued forecasts per window. The last window had 34 correct out of 68 issued and 184 abstentions. Selecting high scores did not reliably improve accuracy. This is a diagnostic filter, not a validated confidence estimate.

The [audit](../data/gaspulse/selective.json) includes 2021 calibration scores and 2022–26 decisions. In [the scorecard](../web/data/selective.json), each point is [issued count, correct count] in the corresponding original window. Run `uv run pytest tests/test_selective.py` to verify all counts and live safeguards. To recompute from the original Yahoo TTF=F chart response starting October 23 2017 and ending December 28 2026 without changing saved files, run the following command.

```sh
uv run python -c 'from pathlib import Path; from gaspulse import selective, study; print(selective.evaluate(study.daily["prices"](Path("chart.json").read_bytes(),study.END+study.DAY))[1])'
```

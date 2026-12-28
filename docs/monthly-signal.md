# Do short-range ice forecasts anticipate next month's market direction?

Registered 2026-12-28 UTC before comparing short-range predictions with prices.
Freeze the repository at 8fcb7b7. The seasonal price results, historical ice
skill and some market levels were already known. This is exploratory research.
Leave the seasonal test, model parameters and live archives untouched.

## Timeline and availability

Use the last calendar day of July, August and September to call the direction
of the following month's published level relative to the issue month's level.
The price in the issue month is only a reference for scoring, never an input.
Use [the original replay](daily-backtest.md) and [ice trend](ice-trend-test.md)
unchanged. Issue minus two days is the ice input. Training data follow the
replays' eight-day finalization rules. One probability per model and lead
(1, 3, 7, 14 calendar days after issue) on each issue date. Do not forward-fill
monthly prices into daily observations. Stop on incomplete coverage.

For each target day compute normal open probability across the same 20 previous
years and ±7 calendar days as the original, on final observed target states
available by issue minus eight days, without conditioning on the input state.
Apply the same add-one smoothing. Above normal predicts European gas up, Asian
LNG down, Asia/Europe ratio down, and both freight indicators down. Below
normal reverses those calls. Exact equality uses the calendar benchmark.
These are hypotheses about cargo diversion and shipping capacity.

Use data/prices.csv. Compare the sign of changes in PNGASEUUSDM, PNGASJPUSDM
and their Asia/Europe ratio for 2018–2025, after Yamal LNG started. Use IGREA
(a global activity proxy derived from bulk rates) and PCU483111483111
(US deep sea freight PPI) for 2010–2025, after full transits began. Use the
published index level for both. Up means strictly higher; flat counts as
not up. The benchmark predicts up when at least three of the same five
calendar-month changes in the preceding five years were up.

## Decision

Report all 40 combinations. Score the share of correct directions on the
same months. Report count correct, benchmark, percentage-point difference
and first/second half differences (split years evenly). Shuffle whole outcome
years, preserving month order and the original calls. The one-sided p-value
tests whether the model's hit count is unusually high under random pairing.
Enumerate 8! gas permutations. For freight use 100,000 common permutations
(NumPy default_rng seed 20261228, independent row sorts of uniform draws,
add one to numerator and denominator). Holm-correct across all 40 tests.
Flag a candidate only if adjusted p < 0.05, accuracy > 50%, and the model
beats the calendar benchmark overall and in both halves. No alternative
cutoffs, sample windows, outcomes or retries after inspection.

These are revised monthly indicators with simulated historical ice availability,
not tradable returns. No intramonth price, publication-vintage, execution,
fees, risk or profit test. Only 8 or 16 annual blocks and potential changes
across years limit the shuffle comparison. No causal or live trading claim.

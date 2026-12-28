# Prospective comparison starting December 28, 2026 UTC

Registered before issuing any live ice-trend probabilities. Keep both the
[original](short-range.md) and [historical experiment](ice-trend-test.md)
unchanged. The historical gains motivated this test and do not count as live
observations. No automatic model replacement or tuning.

On each UTC issue day, pair the original forecast with a separately timestamped
ice-trend forecast using the same input date and route state. December 28's
original was issued earlier today. Use the same archived observations for this
first pair. Never backfill a past issue. Skip if the original is absent.
For each 1, 3, 7 and 14 day target use the registered tree settings, 22
features and 75/25 blend. Use the actual input-to-target gap in training in
place of the simulated two-day reporting delay. Use only complete final
training rows from the registered annual window. The latest 15 days can be
preliminary. If those features are incomplete, copy the original probability,
flag it and count it as a tie. Save once under data/observatory/trend/.

Use the original immutable score's first final raw satellite outcome for
both models. Derive both scores from the frozen probabilities and common
outcome, matching issue, input, horizon and target. Never score preliminary,
missing or unpaired data. Count open at 50% or higher. Show correct calls,
accuracy, actual open days detected, false alarms and mean squared probability
error (Brier). No denominator means unavailable. Report counts pending.
Group by UTC target day, Monday-start week or calendar month, both per lead
and pooled with equal weight per forecast. Different leads can share a target.
Periods can be partial. No independence or significance claims.

Review 2027 target dates once final observations arrive. Report all-year and
June–November results separately for all four leads. Compare open-day recall,
accuracy and Brier using the same rule as the historical test. No early winner
declarations. A quiet winter may produce high accuracy without testing openings.

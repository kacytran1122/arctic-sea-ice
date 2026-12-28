# European gas forecast combinations

Register before scoring blends. Freeze fe892a8, including the six
[archived model calls](gas-models.md). Individual scores and outcomes
are already known. This is an exploratory test, not fresh validation.
No tuning, alternative weights, re-fitting, dropping dates or retries.

Use all 69 August–October directions in 2004–2026. For each target,
each of the preceding five same-month directions has one vote.
Give the selected model's archived up or flat/down prediction two votes.
Majority of seven wins. This is the smallest integer model weight that
can overturn a narrow majority without creating a tie. A 4–1 or 5–0
calendar majority stands. Do this separately for Chronos-2, Ridge and
Random Forest with and without ice. Compare against the original
five-vote calendar. Stop on any mismatch in dates, outcomes or baseline.

Report hits, changed calls, gains and losses. Reuse the paired bootstrap
from scripts/gas_models.py, 100,000 common whole-summer draws, NumPy
default_rng 20261228, Bonferroni 95% family intervals over nine paired
comparisons (six against the calendar, three adding ice). Require a
positive lower bound against the calendar for evidence of improvement.
To claim additional ice benefit also require a positive lower bound
versus the corresponding no-ice blend. Report raw gains separately.
This assumes exchangeable summers. Sparse differences, prior selection,
revised data and possible Chronos pretraining overlap limit inference.
No profit, intramonth or live trading evaluation.

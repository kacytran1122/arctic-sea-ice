# Do Asian departures precede tighter European supply?

Frozen before lag scoring. Same-month findings and source coverage known. Retrospective, exploratory, no alternative leads or tuning.

Use [the monthly data](monthly-chain.md), unrevised for this analysis. January 2020 through December 2025 has 72 paired departure months. No monthly 2019 destination split. At each h of 1, 2, 3 calendar months use every departure month t with t+h through December 2025. Never wrap, fill gaps or control for future shipments.

For one additional Asia-bound Yamal departure at t, estimate two separate changes from t to t+h: EU27 imports of Russian LNG (million m³ gas, expected negative) and monthly mean Dutch TTF (€/MWh, expected positive). This is an import proxy for supply. It excludes other origins and other gas sources. Use OLS with departure calendar month and year fixed effects and total recorded Yamal departures at t. Cluster by departure year, CR1 and Student t with years minus one degrees of freedom as in monthly-chain.md. Show unadjusted 95% intervals and Bonferroni simultaneous 95% intervals across all six primary estimates. Require both simultaneous intervals entirely on the expected sides of zero at the same horizon to flag support.

Secondary check only: repeat with 100,000 m³ additional estimated Asia-bound LNG and control for total estimated export volume at t, limited to LNG-T3 departures 2020–24. Keep future import and price data through December 2025. Same six-interval correction within this separate panel. Cannot rescue a failed primary result.

Few years, overlapping outcome windows, incomplete vessel coverage, price shocks and possible reverse causality limit interpretation. These are associations, not a trading simulation. No claims of causal displacement, real-time predictability or total gas availability.

## Findings

Across 71, 70 and 69 paired months respectively, the estimated European import changes were −37.3, +29.8 and −4.1 million m³ per extra Asia-bound voyage. TTF changes were +2.00, +5.52 and +9.80 €/MWh. All intervals include zero even without adjustment. Neither panel met the joint criterion at any horizon. The direction of both estimates at one and three months is consistent with the hypothesis but also compatible with chance.

Follow [the monthly input instructions](monthly-chain.md#reproduce) and run `PYTHONPATH=src uv run python scripts/yamal_lags.py directory path/to/LNG_tanker_voyage.csv`. The script checks the prior monthly results and archived inputs before writing [lag results](../web/data/yamal-lags.json). In each record mid is the estimate, lo/hi the ordinary interval and low/high the simultaneous interval.

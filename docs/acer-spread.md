# Does ice predict the JKM less TTF spread better than seasonality?

Frozen before joining or scoring. Exploratory monthly replication of the pre-existing regional spread rule in ice-impact.md. Some benchmark levels were visible during source checks. Daily live test unchanged.

Use ACER AEGIS item 1220, S&P Global monthly JKM and TTF, in EUR/MWh, full precision table fields. Use complete calendar years 2019–2025. Require all 84 months, no substitutions. Spread is JKM less TTF. Score whether it increases from the previous month, ties count as flat or down. This tests the price implication only, not route, supply or causal links.

Use 2019 as initial history. Score August, September and October 2020–2025 (18 calls). Seasonality predicts up if a strict majority of the previous up to five available years had an increase in that same month. Use the fixed seven-day ice opening probability anomaly at prior month end from data/gas-ice.json. Above-normal opening predicts flat or down, below-normal predicts up, zero uses seasonality. No tuning. Compare paired accuracy and wins/losses. Use the existing one-sided exact year-block sign flip on annual ice minus seasonality hit counts (64 assignments). No claim of independent months, profitability or out-of-sample validation. Revised historical data, not live calls. Publish derived differences and outcomes only.

## Result

Ice scored 7/18 and seasonality 9/18. On the ten disagreements, ice won four and lost six. Only 2024 changed the net score (0 versus 2). All 64 sign flips give a difference at least as large as the observed −2, so the one-sided p-value for ice improvement is 1. This provides little information about the true effect with only one nonzero annual difference.

Save the [ACER table](https://aegis.acer.europa.eu/chest/dataitems/1220/view) as HTML, then run `PYTHONPATH=src uv run python scripts/acer_spread.py path/to/table.html`. The dashboard rounds the archived differences to four decimal places after scoring. The separate daily study uses different quotes, units and a seven-day horizon.

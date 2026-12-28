# Does ice predict the JKM less TTF spread better than seasonality?

Frozen before joining or scoring. Exploratory monthly replication of the pre-existing regional spread rule in ice-impact.md. Some benchmark levels were visible during source checks. Daily live test unchanged.

Use ACER AEGIS item 1220, S&P Global monthly JKM and TTF, in EUR/MWh, full precision table fields. Use complete calendar years 2019–2025. Require all 84 months, no substitutions. Spread is JKM less TTF. Score whether it increases from the previous month, ties count as flat or down. This tests the price implication only, not route, supply or causal links.

Use 2019 as initial history. Score August, September and October 2020–2025 (18 calls). Seasonality predicts up if a strict majority of the previous up to five available years had an increase in that same month. Use the fixed seven-day ice opening probability anomaly at prior month end from data/gas-ice.json. Above-normal opening predicts flat or down, below-normal predicts up, zero uses seasonality. No tuning. Compare paired accuracy and wins/losses. Use the existing one-sided exact year-block sign flip on annual ice minus seasonality hit counts (64 assignments). No claim of independent months, profitability or out-of-sample validation. Revised historical data, not live calls. Publish derived differences and outcomes only.

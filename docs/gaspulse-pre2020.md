# Pre-2020 equal-budget check · 29 December 2026

Registered before calculating results. Primary source is the [ICE front-month CSV](https://github.com/yaswanthdvs/time_series_forecasting/blob/721c83fc7d8e0fb8eba5fc7a8a7b2f697b25e4c0/dutch_ttf_prices/ICE_Dutch_TTF_Natural_Gas_Futures_Historical_Data.csv) described by its publisher as Investing.com TFAc1. Require SHA-256 0368e530e4a68d10caca43a9d5d04fe15f60d90810cd6e0cab747c3ad93ccc0e and 512 pre-2020 observations. This file is new to the four-model comparison. It represents the same market and dates already used elsewhere. Secondary diagnostic is [Yahoo NYMEX TTF=F](https://query1.finance.yahoo.com/v8/finance/chart/TTF=F?period1=0&period2=1577836800&interval=1d), 551 observations, first 23 October 2017. Verify against the prior training archive. Never pool feeds or model histories.

Use each feed's own calendar and pre-2020 prefix. Fit the existing expanding calendar and 21-session return model with at least 160 settled training examples. Require all 274 closes for the trend and volatility state. Start all four decision histories empty on the first eligible 2019 date, retaining the existing unrounded reversal band, prior, adaptive and switching rules. Cold starts may make policies identical. Use only outcomes settled through the decision close. Include every eligible reference whose seventh later close precedes 2020. No future history, backfilled state, new threshold or alternative fit. Compare regenerated NYMEX original calls, probabilities, fixed calls and outcomes against the 2019 initialization archive.

Keep [the same risk budget](gaspulse-equal.md), no stops, entry on close one, exit on close seven, €0.12/MWh total costs and daily marked drawdown. Report total net, drawdown, average size and disagreements. For Fixed minus each peer use paired trade P&L, circular blocks of 21 consecutive origins, 20,000 resamples, seed 29, truncate to sample length. Use Bonferroni percentile intervals (0.05/6 per tail). Require every lower bound above zero on ICE for evidence of an advantage in this transfer check. Distinguish exact ties. No 252-trade windows if too short. Same-market overlap, few blocks, cold starts, vendor revisions and rolls preclude an independent confirmation. Keep live and 2020–26 results separate.

## Findings

| Net EUR after costs | ICE, 232 trades | NYMEX, 245 trades |
| --- | ---: | ---: |
| Original | −51.59 | −3.68 |
| Fixed | −31.28 | −16.78 |
| Adaptive | −51.59 | −3.68 |
| Switch | −31.28 | −19.88 |

ICE forecast dates ran from 25 January through 18 December 2019, NYMEX from 2 January through 19 December. Outcomes end on 31 December. No feed reached 252 eligible trades. The ICE price history is a separate public export, not an independent period. Of 499 common 2018–19 dates, 80 prices matched to three decimals. The NYMEX replay reproduced all 245 archived initialization decisions for both original and fixed, including their outcome dates, original confidence estimates and outcomes.

On ICE, Fixed gained €20.31 relative to Original across 49 different calls. The adjusted interval ran from −€23.67 to +€66.83. Switch and Fixed were identical. Adaptive and Original were identical. On NYMEX, Fixed trailed Original by €13.10, with an adjusted range of −€72.44 to +€39.83. Fixed beat Switch by €3.10, with an adjusted range of −€25.77 to +€40.37. The test failed the predeclared criterion. Neither a reliable advantage nor a pure chance explanation is established.

No rules changed. These continuous-price estimates include potential roll gaps and assume fills. The [2017–19 training history](gaspulse-before-2022.md) is already part of model development. Only future locked comparisons can presently give this project a clean chronological test.

## Reproduction

From the repository root, use a temporary folder to avoid modifying the source files.

```sh
folder=$(mktemp -d)
curl -fsSL 'https://raw.githubusercontent.com/yaswanthdvs/time_series_forecasting/721c83fc7d8e0fb8eba5fc7a8a7b2f697b25e4c0/dutch_ttf_prices/ICE_Dutch_TTF_Natural_Gas_Futures_Historical_Data.csv' -o "$folder/ice.csv"
curl -fsSL -A Mozilla/5.0 'https://query1.finance.yahoo.com/v8/finance/chart/TTF=F?period1=0&period2=1577836800&interval=1d' -o "$folder/nymex.json"
uv run python -m gaspulse.pre2020 "$folder/ice.csv" "$folder/nymex.json"
```

Only the aggregate scorecard in web/data/pre2020.json is regenerated. Existing live orders, historical decisions and confidence histories remain untouched.

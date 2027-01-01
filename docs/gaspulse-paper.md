# Seven-session paper trading protocol · 29 December 2026

Register before calculating P&L. Use all four locked forecasts per reference date, 2 January 2020 through 16 December 2026. Use Yahoo NYMEX TTF=F completed daily closes through 28 December, including the vendor revision available on 29 December. Check dates and directions against the archive. Enter at the next reported close, after the forecast is available. Exit at the seventh close after the reference. This leaves six close-to-close moves. Buy higher, sell short flat/down. Each signal has one MWh of exposure per model, up to six overlapping MWh after each close. No compounding or netting of costs.

Assume €0.01/MWh fees and €0.05/MWh adverse slippage per side, €0.12 round trip. These are scenarios, not broker quotes. Also show double costs. Report total gross, net, daily marked peak-to-trough drawdown after costs, net winning trades, calendar-year net by exit and a paired calendar-month block bootstrap of mean net per trade (10,000 resamples of whole exit months with replacement, seed 29, percentile 95%). Zero cash benchmark. Treat intervals as descriptive given prior model selection, overlapping positions and serial dependence.

Continuous prices may jump across rolls. Also report a prespecified lower roll-risk subset using only origins on calendar days 1–10. Neither proxy confirms executable fills. No leverage assumptions, margin interest, taxes, funding, liquidity or impact beyond slippage. A one-MWh unit is a scale, not a tradable lot. No extrapolation of profits to investor returns.

Forward from registration, queue only complete unsuspended four-model calls before noon UTC on the day after the reference, before any entry close is observed. Lock sides and a single monthly NYMEX contract two calendar months beyond the reference month. Use its vendor close at both dates and for marks on the same TTF session clock. Freeze fills. Keep any missing price pending and flagged. Do not replace missing prices with continuous quotes. Later signal revisions do not erase trades. Show closed net separately from open liquidation P&L with both costs reserved. No real orders.

## Results

Run `uv run python -m gaspulse.paper` to regenerate web/data/paper.json from the archived calls and vendor history. Later vendor revisions may change P&L. The scheduled job only updates the separate forward book under data/observatory/gaspulse.json. Use the paper.orders reference date and paper.quotes symbol/date keys to reconcile each fill. Arrays follow Original, Fixed, Adaptive, Switch.

| Model | Gross EUR | Net EUR | Worst drawdown EUR | Double-cost net EUR | Early-month net EUR |
| --- | ---: | ---: | ---: | ---: | ---: |
| Original | 476.20 | 266.08 | 1,978.14 | 55.96 | 258.04 |
| Fixed | 1,331.18 | 1,121.06 | 1,623.74 | 910.94 | 84.12 |
| Adaptive | 768.69 | 558.57 | 1,978.14 | 348.45 | 314.24 |
| Switch | 651.76 | 441.64 | 1,978.14 | 231.52 | −31.34 |

All 1,751 trades per model incur €210.12 total assumed costs. Each model lost money in 2021 and 2024. All four 95% intervals for mean net included zero. The 579 early-month trades have a different sample size and regime mix. Their ranking changed. A daily position-based reconciliation reproduced every model's net and drawdown. No historical single-contract execution record was available from the sampled expired Yahoo symbols. This evidence is insufficient to allocate capital.

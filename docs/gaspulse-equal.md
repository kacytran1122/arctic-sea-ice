# Same risk budget · 29 December 2026

Registered before the paired comparison. The four net totals and drawdowns are already known from the sizing arm of the risk experiment. Fixed was selected after seeing them. This is exploratory, with no new holdout or parameter search.

Use the same 1,751 frozen 2020–26 signals for all four models and the same sizing schedule. Each reference uses the sample standard deviation of its last 20 daily TTF=F changes. Exposure in MWh equals the smaller of one and €1 divided by twice that deviation (denominator floor €0.50/MWh). This gives up to €1 of two-standard-deviation exposure per trade. It does not cap losses or equalize portfolio volatility. Up to six positions overlap. No stops. Enter on close one, exit on close seven, €0.12/MWh round trip. Compare daily marked maximum drawdown, net profit, annual marked profit and years leading outright. Reconcile profit and drawdown to the previously published values.

Compare Fixed with each rival on matched dates. Report differing directions, strict wins and ties in all 1,500 overlapping 252-trade windows by realized net. Resample the 28 consecutive calendar quarters of paired daily marked P&L in common across all models, with replacement, 20,000 samples, seed 29. Use Bonferroni percentile bounds (0.05 divided by six in each tail) for approximate family-wise 95% intervals for total differences. Require all three lower bounds above zero for evidence of a consistent profit advantage. Show the point estimates separately. Sparse quarters, sample reuse, rolls and dependence limit inference.

Live from registration, include only still-queued orders before noon UTC on the issuance date and subsequent eligible orders. Freeze the same pre-entry size. Multiply the separate one-MWh paper book's dated-contract open or final P&L after costs by that size. Ignore stop exits in this series. Preserve existing positions. No money committed.

## Findings

| Fixed versus | Differing dates | Fixed wins / ties / losses | Net advantage EUR | Adjusted range EUR |
| --- | ---: | ---: | ---: | ---: |
| Original | 372 | 1,117 / 0 / 383 | 158.57 | −192 to 672 |
| Adaptive | 268 | 1,015 / 0 / 485 | 90.61 | −149 to 372 |
| Switch | 140 | 814 / 53 / 633 | 116.73 | −138 to 479 |

Fixed ranked first in 2022, 2024 and 2026. It lost money in 2020 and 2024. None of the adjusted intervals excludes zero. These overlapping windows are dependent. Historical prices use continuous futures and may include roll gaps. Prospective paper trades use a single dated contract per trade. Each paper order stores its sizing.open or sizing.net array in Original, Fixed, Adaptive, Switch order, separate from the stop book.

Reproduce with `uv run python -m gaspulse.equal`. The run verifies the prior sizing-only totals and daily drawdowns before writing web/data/equal.json.

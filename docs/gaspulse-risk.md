# TTF risk overlay · 29 December 2026

Register before running. Audit the original dates, traded sides, charges, running peaks and troughs independently. Reconcile the four baseline totals and drawdowns before comparing. Keep every archived forecast and all 1,751 dates. Same continuous history and timing as gaspulse-paper.md, with pre-2020 history only to initialize volatility.

One rule for every model. At the reference close compute the sample standard deviation of the last 20 daily price changes in EUR/MWh. Set adverse distance to twice that deviation with a €0.50/MWh floor. Set MWh to min(1, €1 / distance), frozen before entry. This €1 trigger budget excludes costs and gaps. Fractional units are simulated. Enter next close. A close at or beyond the adverse distance from entry queues exit at the NEXT reported close. Never assume an intraday fill or fill at the threshold. Exit no later than the original seventh close. Count early exits only when earlier than scheduled. Charge €0.06 per side per MWh. No compounding or cost netting.

Compare baseline, stops only, sizing only and both. Primary success per model requires higher total net AND lower daily marked drawdown with both. Show mean size and a diagnostic baseline scaled to the same mean entry size (ex post, not tradable). Check net gains with paired monthly marked P&L resampling, 10,000 draws of 84 months with replacement, seed 29, 95% percentile range for cumulative difference. Exploratory only given sample reuse. No tuning.

Forward book alongside the untouched original, starting with orders still queued today before noon UTC. Use the same dated contract and frozen quotes as baseline. Save sizing before entry. Require consecutive observed session marks, flag gaps and retry instead of skipping. Keep any completed exits locked. Separate open liquidation estimates from realized net. No brokerage orders.

## Results

| Model | Baseline net | Stops only | Sizing only | Both | Baseline drawdown | Both drawdown |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Original | 266.08 | 357.84 | 182.90 | 162.33 | 1,978.14 | 125.63 |
| Fixed | 1,121.06 | 1,102.43 | 341.47 | 302.00 | 1,623.74 | 110.87 |
| Adaptive | 558.57 | 670.54 | 250.85 | 220.06 | 1,978.14 | 125.63 |
| Switch | 441.64 | 568.68 | 224.74 | 214.58 | 1,978.14 | 125.63 |

Amounts in EUR rounded from the displayed three-decimal data. Drawdowns are loss magnitudes. Zero of four met both objectives. Mean initial exposure was 0.443 MWh. Sizing alone accounted for most of the drawdown reduction. Adding stops to sizing reduced net in every case. The paired intervals all included zero.

The identical original, adaptive and switch baseline drawdowns were independently reconciled to identical daily net exposure between 5 October 2021 and 31 March 2022. The fixed book had different exposure on 33 days. Replaying the same continuous marks through the prospective stop code reproduced the four simulated controlled profits and drawdowns. This checks accounting only. Continuous prices may cross rolls, and the models were developed on these dates. Forward prices are for dated contracts, so live results can differ.

Run `uv run python -m gaspulse.risk` with the vendor history to regenerate web/data/risk.json. Reject calendar, direction, baseline P&L or drawdown mismatches. Each live paper order stores a separate risk object. Its positions follow Original, Fixed, Adaptive and Switch. An open value reserves both trading costs.

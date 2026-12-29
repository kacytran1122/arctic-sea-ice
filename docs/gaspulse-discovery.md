# GasPulse discovery v1

Rules committed before scoring. The 21-session return Ridge expert already scored 601/1,051 (57.2%). The archive has been studied. Only future locked calls are new evidence. No tuning, second attempts, automatic promotion or trading.

## Search

Use the existing daily TTF=F log closes. Each month generate expressions comparing a short window with a longer one. Enumerate windows of 3, 5, 10, 21, 42 and 63 observed sessions, all ordered short/long pairs. Use four families on daily log changes within each window.

* Drift is the mean change.
* Volatility is the population standard deviation.
* Breadth is the fraction of positive days.
* Efficiency is the signed sum divided by the sum of absolute changes, zero if motionless.

For each pair and family generate both strict comparisons (short above long and short below long). Predict up if true and flat/down otherwise. This yields 120 candidate signals without generated code or external services.

## Selection and evaluation

On the first observed origin each calendar month, backtest the 120 formulas on the latest 504 origins whose seven-session outcomes have settled by that close. Rank by correct calls descending, breaking ties by family order above, ascending short window, ascending long window, above before below. Keep the first three distinct families and freeze their formulas for that month. The only primary forecast is their majority vote. Never choose using future outcomes.

Score on the same 1,051 origins as the [previous experiment](gaspulse-agent.md), checking targets against the archived ledger. The comparator is the saved 21-session return expert's actual forecasts on those dates. Show yearly hits, paired gain and the same 95% block interval (21 observations, 10,000 draws, seed 20261229). Require more than 601 hits and positive lower bound for paired gain to claim evidence of improvement. Show training ranks only as in-sample diagnostics.

Live starts with a search at the first eligible issue on or after the Dec 28 2026 close. Repeat on the first eligible issue each new month. Preserve the selected formulas between issues. Use the same origin gate, issue window and settlement as the existing agent. Store all three votes, majority, contemporaneous 21-session call and selection history. Show outcomes separately from backtest scores, with individual live accuracy grouped by exact formula. No retrospective live fills.

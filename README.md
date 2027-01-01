# GasPulse

[Dashboard](https://arctic-sea-ice.career-kitchen.workers.dev/) · [Live calls](https://arctic-sea-ice.career-kitchen.workers.dev/#live) · [Five-year check](docs/gaspulse-five-years.md) · [Combined test](docs/gaspulse-combined.md) · [Individual tests](docs/gaspulse.md)

[Can switching beat 58.8%?](docs/gaspulse-selector.md) Switching scored 58.4% across 1,751 forecasts in 2020–26, eight fewer hits than fixed reversal. The dashboard compares all four policies on the same dates and tracks the selected model live.

[Can market conditions tell us when to reverse?](docs/gaspulse-adaptive.md) The adaptive rule got 58.7% right across 1,751 calls from 2020–26. The original scored 58.0% and the fixed reversal scored 58.8%. The differences could be luck. We track all three on the same live closes.

[Did it hold up before 2022?](docs/gaspulse-before-2022.md) No. The original got 61.6% right in 2020–21. Reversing 62 calls cut accuracy to 56.8%. These dates were outside the reversal score but had already contributed to training.

[What if we reverse calls from 50% to below 55%?](docs/gaspulse-reverse.md) We got 746 of 1,246 right (59.9%). We beat 57.2% in 695 of 995 windows. We chose the range after seeing historical results, so we track both directions live.

[How often was 52.1% right?](docs/gaspulse-daily-replay.md) We got 11 of 23 right across 1,246 daily forecasts. We could replay the price rule across all 995 windows. None of those 23 calls had enough dated contract history to repeat both live checks.

The [daily direction forecast](docs/gaspulse-matched.md) checks the continuous Yahoo Finance price against dated NYMEX contracts from the same provider. This series includes low-confidence calls and is scored separately from the selective model.

[Confidence calibration](docs/gaspulse-calibration.md) reduced mean overconfidence from 9.5 to 3.5 percentage points. Probability error increased, and the challenger lost 10 correct calls. The original direction remains primary. The dashboard tracks both prospectively.

The [historical accuracy filter](docs/gaspulse-accuracy.md) forecasts seven-session TTF direction when similar past forecasts have a sufficiently high adjusted hit rate. It scored 209/345 (60.6%) at 27.7% coverage. Only 564 of 995 overlapping windows exceeded 57.2%. Live tracking starts with the first eligible, verified close and excludes the replay.

The earlier [selective model](docs/gaspulse-selective.md) issues only strong, aligned price forecasts. It classified 133 of 253 correctly (52.6%) and exceeded the target in 480 of 995 windows. The Live view distinguishes abstentions, unavailable prices and pending outcomes.

The [252-forecast simulation](docs/gaspulse-checkpoint.md) scored 152/252 (60.3%) in the latest period. Across 995 overlapping windows, 407 exceeded 57.2%. The conditional model and the price benchmark made identical forecasts. Historical windows are excluded from the live counter.

The [conditional model](docs/gaspulse-confidence.md) retains the price benchmark unless fundamentals meet a predefined evidence threshold. No historical override qualified. Both models achieved 57.1% on the same 1,046 dates. The live evaluation uses the first 252 issued forecasts.

The [regime selector](docs/gaspulse-regime.md) learns from settled disagreements between price and fundamentals under four return and volatility conditions. Its seven-session accuracy was 53.5% versus 57.1% for price on 1,046 matched dates.

The [combined TTF model](docs/gaspulse-hybrid.md) fits six price signals and four fundamental indicators on settled outcomes. Over 1,046 matched seven-session forecasts, the combined model scored 53.0%, the price ensemble 54.6% and the 21-session benchmark 57.1%. All three are tracked prospectively.

The [fundamentals model](docs/gaspulse-fundamentals.md) evaluates EU gas stocks, Berlin heating degree days, pipeline inflows at Dornum and LNG carrier arrivals at Melkøya. Seven-session accuracy was 52.7% against 57.1% for the return model on 1,046 matched forecasts. Monthly selection and prospective scoring run with the existing monitor.

The [discovery agent](docs/gaspulse-discovery.md) compares 120 price formulas each month and locks three votes. It got 537 of 1,051 directions right (51.1%) against 601 (57.2%) for the 21-session return model. Live calls and individual votes are scored separately.

The original [seven-session agent](docs/gaspulse-agent.md) chooses among six price signals and flat/down using the last 126 settled calls. It scored 52.8% against 54.0% on the same 1,051 dates. The live log tracks the agent and all six candidates separately.

GasPulse compares seasonality with the same model plus greenhouse lights, factory heat, LNG anchorage, wind revisions and pipeline flow. In the five-year seven-session test, accuracy was 50.7% versus 49.1% for seasonality, within sampling uncertainty. In the shorter replay, the combined model improved direction accuracy at 7 and 14 sessions and lost accuracy at 1 and 3. GasPulse lives in `gaspulse/` alongside the original studies. Run `uv run python -m gaspulse.study` for the scheduled check. See the protocol for historical inputs and replay instructions.

## Arctic sea ice and shipping costs

[Open the Arctic shipping observatory](https://arctic-sea-ice.career-kitchen.workers.dev/arctic/) · [Gas simulator and live scoring](docs/live-gas.md) · [Live model comparison](docs/live-comparison.md) · [Daily outlook rules](docs/short-range.md)

Forecasts when the sea route north of Russia opens each summer, then tests whether that predicts freight or gas prices. For shippers and insurers.

**Answer so far: no.** The ice forecast called none of the four prices tested. The record is short, so only big effects would have shown.

## Results on December 27, 2026

| | |
|---|---|
| Usual opening date | August 19, off by 11 days on average and by 37 at worst |
| Trend line for 2027 | 62 open days, off by 23 on average |
| Prices called by the forecast | 0 of 4 |
| Prices that moved with the real season | 1 of 4, US deep sea freight, barely |
| Full crossings in 2026 | 175, about 0.05% of world sea cargo |
| Contract paying $10,000 a day under 60, last 20 years | $181,000 |
| The same, counting warming | $103,000 (90% range $49,000 to $161,000) |

The season forecast misses by 21.8 days on June 1 and 21.3 on July 1, against 23.0 for a plain trend line. It does no better than the average at naming the opening date. The first forecasts made in advance are due on June 1 and July 1, 2027.

## How it works

1. **Ice maps.** Daily satellite maps from NSIDC, free and without a sign-in. A day counts as open when water with less than 15% ice links the Kara Sea to the Bering Strait.
2. **Forecast.** A straight line through the last 20 seasons, plus a ridge regression that estimates how far that line will miss, from ice cover in late spring and the September before.
3. **Price.** The average payout over the misses the forecast made in the past.
4. **Price test.** Do gas and freight prices move with the length of the season, and could the forecast have called it? Rules fixed first, in [docs/price-test.md](docs/price-test.md).
5. **Observatory update.** GitHub Actions checks for new ice every six hours and saves the forecasts on June 1 and July 1. A saved forecast is never overwritten.
6. **Page.** Vite, TypeScript and Observable Plot, served as static files by Cloudflare.

The rules were written down before any model was run: [docs/method.md](docs/method.md). How the results compare with the first project notes: [docs/results.md](docs/results.md).

## Run it

Needs [uv](https://docs.astral.sh/uv/) and Node 22.

```sh
uv run seaice site                # render both pages from committed data
npm --prefix web ci
npm --prefix web run dev          # open the page

uv run pytest                     # tests
npm --prefix web test
uv run python scripts/results_check.py   # extra figures in docs/results.md
uv run python scripts/price_test.py      # each December: new prices, then the price test
uv run python scripts/price_checks.py    # extra figures in docs/price-test.md
```

`uv run seaice build` remakes the whole table from 1978. It downloads about 4 GB, and is only needed if the definition of an open day changes.

## Where things are

| Path | What it holds |
|---|---|
| `data/daily.csv` | One row per day since October 1978: open or not, and ice cover in four seas |
| `data/maps.json` | Ice maps for every September 15, plus the latest day |
| `data/prices.csv` | Monthly gas, freight and oil prices from FRED |
| `data/voyages.csv` | Full crossings and cargo per year, read off a chart by the Centre for High North Logistics |
| `data/price_test.json` | Result of the price test, shown on the page |
| `forecasts/` | Saved forecasts, one file each |
| `src/seaice/` | Download, route finding, forecast, contract price, price test |
| `web/` | The page |

## Limits

This is a study, not sailing advice, and nobody is selling the contract. Satellite squares are 25 km wide and cannot see scattered ice that could still damage a ship.

## Data

Meier, W. N., Fetterer, F., Windnagel, A. K., Stewart, J. S. and Stafford, T. (2026). NOAA/NSIDC Climate Data Record of Passive Microwave Sea Ice Concentration, [version 6](https://doi.org/10.7265/b18j-z797), and the [near-real-time version 4](https://doi.org/10.7265/tm2n-1m33).

## Operations and research

[Monitoring and annual review](docs/operations.md) · [Free data sources and interview guide](docs/fieldwork.md) · [Prospective transit test](docs/transit-test.md)

### Open-day detection

The [ice-trend comparison](docs/ice-trend-test.md) is a historical experiment.
Run `uv run python scripts/ice_trend_test.py` against the pinned observations
and baseline to reproduce web/public/ice-trend.json. The live model and both
forecast archives are separate. See the [paired results](https://arctic-sea-ice.career-kitchen.workers.dev/observatory/#backtest)
for missed openings, false alarms and the uncertainty in the gains.

### Short-range ice and next-month prices

[View the price comparison](https://arctic-sea-ice.career-kitchen.workers.dev/observatory/#signals).
Neither model passed the [registered market screen](docs/monthly-signal.md).
The strongest hit rate was 31 of 48 months for US deep-sea freight with the
14-day ice-trend model. The unadjusted whole-year shuffle p-value was 0.1422.
This historical direction test does not estimate investment returns.
Reproduction uses `uv run python scripts/monthly_signal.py` with data from
8fcb7b7. Results in web/public/monthly-signal.json stay fixed during live updates.

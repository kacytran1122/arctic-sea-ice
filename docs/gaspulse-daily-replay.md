# How often was 52.1% right?

Rules recorded before scoring. The full-period price benchmark is already known. This is an exploratory replay of the [daily forecast](gaspulse-matched.md). No changes to the historical confidence rule or live ledger.

Use the 2021 warm-up and every one of the 1,246 archived TTF=F forecasts from 2022–26. Recompute confidence using only outcomes settled by each close, including shadow predictions. Keep the 21-session price direction. Score against the seventh subsequent close. Select forecasts that displayed 52.1% (rounded to one decimal percent), both directions. Report the unchanged-or-lower subset separately. For context, report the preselected 50% to below 55% band and all dates. Count unique forecasts once. Show a 95% descriptive range from 10,000 circular resamples of 21 consecutive origins, seed 20261229, excluding draws without matches.

Replay all 995 overlapping windows of 252 opportunities. Store hits and count per window. Zero matches means no estimate. Adjacent windows share 251 dates. Do not pool window counts. Compare the observed rate with the displayed confidence. No search for a better band.

Try the free dated Yahoo NYMEX contracts for every relevant month. A separate contract check requires both candidate closes on the origin and end date and a unique match to the continuous close at three decimals on each date. Report coverage separately. Expired contracts were missing in spot checks. The full replay tests the forecast rule only. Historical availability at issue time, revisions and scheduled runs cannot be recreated from final prices.

## Results

| Daily calls | Right | Hit rate | Windows with calls |
| --- | ---: | ---: | ---: |
| 52.1% | 11/23 | 47.8% | 547/995 |
| 52.1%, flat or down | 7/19 | 36.8% | 414/995 |
| 50% to under 55% | 132/305 | 43.3% | 995/995 |
| All | 705/1,246 | 56.6% | 995/995 |

The 95% block range for 52.1% was 20.0% to 85.7%. The latest window had three hits in ten tries. Only 23 unique forecasts displayed 52.1%, so we can’t distinguish that estimate from chance. Today’s 66 hits in 126 similar markets feed the confidence formula. Those 126 calls had different confidence scores of their own.

Yahoo returned 404 for 59 expired monthly tickers. Only 11 of the 1,246 forecasts had unique dated matches at both ends. Those 11 were correct but clustered at the end of the sample. None displayed 52.1%. This check tells us little about live performance.

Run `uv run python -m gaspulse.daily_replay` to rebuild the chart offline using the archived [price decisions](../data/gaspulse/accuracy.json) and [contract checks](../data/gaspulse/daily_contracts.json). The check file stores availability and matching flags without raw quotes.

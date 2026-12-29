# How often was 52.1% right?

Rules recorded before scoring. The full-period price benchmark is already known. This is an exploratory replay of the [daily forecast](gaspulse-matched.md). No changes to the historical confidence rule or live ledger.

Use the 2021 warm-up and every one of the 1,246 archived TTF=F forecasts from 2022–26. Recompute confidence using only outcomes settled by each close, including shadow predictions. Keep the 21-session price direction. Score against the seventh subsequent close. Select forecasts that displayed 52.1% (rounded to one decimal percent), both directions. Report the unchanged-or-lower subset separately. For context, report the preselected 50% to below 55% band and all dates. Count unique forecasts once. Show a 95% descriptive range from 10,000 circular resamples of 21 consecutive origins, seed 20261229, excluding draws without matches.

Replay all 995 overlapping windows of 252 opportunities. Store hits and count per window. Zero matches means no estimate. Adjacent windows share 251 dates. Do not pool window counts. Compare the observed rate with the displayed confidence. No search for a better band.

Try the free dated Yahoo NYMEX contracts for every relevant month. A separate contract check requires both candidate closes on the origin and end date and a unique match to the continuous close at three decimals on each date. Report coverage separately. Expired contracts were missing in spot checks. The full replay tests the forecast rule only. Historical availability at issue time, revisions and scheduled runs cannot be recreated from final prices.

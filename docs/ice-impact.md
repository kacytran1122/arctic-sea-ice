# Does extra ice information help shipping or gas forecasts?

Locked 28 December 2026 before joining these comparisons. Exploratory. Earlier ice scores, market outcomes and some charter directions are already known. No alternate lags, filters, thresholds or models after scoring. No live or original test changes.

## Voyage delay proxy

Use all July–November Yamal LNG Terminal exports to the five Asian destinations in docs/vessels.md in LNG-T3 2020–24. Unique IMO/start date, all confidence scores. Count calendar days from start to end. Use 2020 as history. For 2021–24 require at least three earlier-year sample voyages completed before departure to the same destination country within ±31 calendar days of the same seasonal date. Report exclusions. Flag a slow voyage when duration exceeds that prior median by more than two days. This is a research threshold, not contractual lateness. No schedule, actual route or icebreaker status is inferred. The analysis conditions on realised destinations.

Use the unchanged Ice trend model in docs/ice-trend-test.md. Issue at departure date using satellite data through two days before it. Target day seven and compare opening probability to the existing 20-year normal, using final reference data through issue minus eight days. Below normal predicts slow, otherwise ordinary. Compare with always ordinary, the classification implied by predicting the prior median. Report slow cases, detections, false alarms and paired accuracy. No threshold optimisation. Cluster by departure summer.

## Monthly direction

Use archived seven-day Ice trend minus normal from data/gas-ice.json at the end of July, August and September. Predict next month's direction versus the preceding month. Above normal predicts lower charter rates, lower route cost, a decrease in Asia minus Europe and an increase in Europe minus US. Below normal reverses each prediction. At equality use seasonality. Actual ties count as flat/down. Calendar predicts up only when a strict majority of the previous five same-month transitions rose. Use all available prior transitions up to five for short series, require at least one. This is a retrospective comparison using revised data.

* Global steam LNG carrier spot charter direction. GECF archive web/public/charters.json 2019–25 plus November 2026 figure 106. July–October 2026 PDF top-origin heights 269.16, 280.08, 285.60, 284.64. Score 2020–26, 2019 warm-up. Global hire cost, not an Arc7 quote.
* Asia LNG minus EU gas and EU gas minus US gas in USD/MMBtu. IMF via FRED, data/prices.csv. Use dollar differences, not the earlier ratio. Score every August–October from Yamal startup summers 2018–26, using 2013–17 for initial history. No assertion that these are executable spreads.
* Supplemental only. Modelled one-way Northwest Europe to Northeast Asia shipping cost direction from the GECF reports in docs/lng.md (all three changes down each year in 2024 and 2025), and November 2026 figure 102 (July–October heights 194.76, 195.24, 194.88, 194.40). Score 2025–26 using 2024 as warm-up. Two summers are descriptive only. This modelled route is not an observed invoice or Arctic voyage.

## Decision

For the four primary comparisons use exact one-sided summer-block swaps of ice versus reference correct counts, with ties retained and Holm correction across all four. Require positive gain with adjusted p below .05. Show gains, losses, sample sizes and all benchmarks. Weather, seasonal trading, vessel selection, port waits and changing market regimes confound these comparisons. No profit, operational safety or causal test.

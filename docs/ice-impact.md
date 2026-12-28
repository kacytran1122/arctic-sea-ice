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

## Sources and results

Use `uv run python scripts/ice_impact.py` for the reproducible report. Append the path to [LNG_tanker_voyage.csv](https://zenodo.org/records/19571058/files/LNG_tanker_voyage.csv) to rebuild data/asia-duration.json. Chuanlong Zhou, LNG-T3, CC BY 4.0, adapted to departure date, elapsed days and country. Three of 59 scored trips show implausible zero or one day durations. An initial extraction guard stopped on the same-day pair before scoring. The script retains all three as the all-records design requires. We cannot tell the true voyage durations from these rows. The 100 source records include 16 warm-up voyages and 25 later voyages without three suitable references.

For charter directions see [2019–23](charters.md), [2024–25](lng.md) and [GECF November 2026](https://www.gecf.org/Portals/0/xBlog/uploads/2026/11/23/GECFMonthlyGasMarketReport-November2026.pdf#page=51). For one-way freight estimates see the re-export sections in the [six GECF reports](lng.md) and [November 2026 figure 102](https://www.gecf.org/Portals/0/xBlog/uploads/2026/11/23/GECFMonthlyGasMarketReport-November2026.pdf#page=49). Decreasing PDF y indicates rising price. Small changes can reflect chart precision. IMF series via FRED are [Asian LNG](https://fred.stlouisfed.org/series/PNGASJPUSDM), [EU gas](https://fred.stlouisfed.org/series/PNGASEUUSDM) and [US gas](https://fred.stlouisfed.org/series/PNGASUSUSDM).

| Test | Ice correct | Reference correct | One-sided p |
|---|---:|---:|---:|
| Slow voyage | 35/59 | 42/59 | 0.938 |
| Global charter | 10/21 | 11/21 | 0.672 |
| Asia minus EU | 8/27 | 17/27 | 0.992 |
| EU minus US | 15/27 | 14/27 | 0.500 |
| Modelled transport cost | 1/6 | 4/6 | Descriptive |

All four adjusted p values are 1.00. There is no demonstrated trading advantage. The slow-voyage alerts caught 15 of 17 flagged outcomes but only 15 of 37 warnings were correct. Conditional on these imperfect labels, preventing a missed slow trip would have to be worth more than 22/15 times the cost of a false alarm to beat never alerting. This ignores the costs of acting on correct alerts. Validate with time-stamped planned arrivals, discharge times and actual charter terms before operational use.

Reproducibility note. The macOS and Linux runs differed in 15 intermediate Extra Trees probabilities. All voyage classifications, market directions, scores and paired tests matched. The published file retains the original macOS estimates. The regression test checks every classification against its own probability sign and requires identical calls and outcomes across platforms.

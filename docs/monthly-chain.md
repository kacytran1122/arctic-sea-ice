# Yamal monthly checks

Plan committed before estimating. Earlier annual and price results, source totals and coverage are known. This is a retrospective mechanism check, not a forecast. No alternative leads or model selection.

Monthly levels, January 2019 through December 2025. Use the same satellite sectors, open-day rule and ACER series as [the annual study](yamal-chain.md). Use mean daily sector ice concentration and number of open days in the month (access proxy, not first opening date). Eurostat nrg_ti_gasm EU27_2020 RU G3200 MIO_M3. Where the EU cell is absent, sum reported current member cells only after reconciling each country's reported partner sum to total LNG within 0.01 million m³. Missing total with no reported amounts contributes zero. No calibration to annual releases.

No verified 2019 monthly destination split. Never allocate annual totals. January 2020 through December 2024 use the annual LNG-T3 voyage filters grouped by export start month. January–December 2025 use CHNL graph 3 direct departures, including Kildin transfers in overall departures only. June one Asian trip per the port table. Count total observed Yamal shipments as export control. AIS coverage is incomplete and changes with source. No inference from a fixed-total partition.

OLS in each row with calendar month and year indicators, plus total observed departures over all 72 shipment months. Scale exposures as follows:
1. Ten percentage points less ice vs open days.
2. One extra open day vs Asia departures.
3. One more Asia departure vs Europe departures (accounting diagnostic only).
4. One fewer Europe departure vs EU Russian LNG imports.
5. 100 million m³ less EU Russian LNG vs TTF.
6. Same decline vs JKM minus TTF.

Primary independent check: one additional Asia departure vs same-month EU Russian LNG imports. Also show the same independent check over 60 LNG-T3 months using 100,000 m³ additional estimated Asian cargo and total estimated Yamal export volume instead of counts (amount_cmb). Do not mix gas and liquid units. Report rows 1, 5 and 6 across all 84 months with calendar and year effects only for context. No total export control for this context.

Report slopes and approximate 95% year-cluster intervals (CR1, t with years minus one df). Few years, correlated data and multiple comparisons make these exploratory. An interval crossing zero is inconclusive. No causal or real-time inference. Shipment month differs from import month and EU imports include other Russian terminals. Do not count a negative regional coefficient as evidence of diversion.

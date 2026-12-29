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

## Results

72 monthly observations. One additional Asia-bound departure coincided with 0.65 fewer Europe departures (approximate 95% interval −1.18 to −0.12). For 60 months the two counts sum to the observed total by construction. In 2025, Kildin transfers make up the remainder. This comparison cannot establish displacement.

The independent estimate is +3.0 million m³ of Russian gas imported as LNG by the EU per additional Asian departure (−48.2 to +54.1). Using estimated liquid volumes and controlling for total observed volume gives +5.7 million m³ of gas per 100,000 m³ of additional LNG to Asia (−48.8 to +60.1). Both intervals include zero. Less ice was associated with more open days, but an extra open day had no clear association with Asia departures. [All estimates and inputs excluding TTF levels](../web/data/monthly-chain.json) are in estimate, lower, upper order.

### Reproduce

Use the [annual source files](yamal-chain.md#evidence-and-replication) named RU and acer plus Chuanlong Zhou's [LNG-T3](https://zenodo.org/records/19571058) voyage CSV, CC BY 4.0, aggregated here by export month and region. The script downloads missing Eurostat all-partner files as needed (e.g. [all2019-01](https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/nrg_ti_gasm?time=2019-01&unit=MIO_M3)). We reconstructed 22 missing EU totals. Monthly reports can differ materially from revised annual data. 2025 monthly counts from [CHNL graph 3](https://chnl.no/news/yamal-lng-export-dynamics-in-2025-2026-and-preliminary-assessment-of-post-2027-logistical-capabilities/) and the [June port table](https://chnl.no/wp-content/uploads/2025/09/LNG-by-each-month-pic-2.png). Use the same repository revision for satellite records.

`PYTHONPATH=src uv run python scripts/monthly_chain.py directory path/to/LNG_tanker_voyage.csv`

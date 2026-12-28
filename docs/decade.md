# How much evidence is behind 10/12? · 28 December 2026

Locked after seeing the original results and checking source coverage, before joining new flows to gas outcomes. Exploratory only. These are reused summers, with revised data and modern pretrained weights. No claim of real-time performance.

1. Audit the original observed-flows.json study using web/public/observed.json at 18b6b17. Compare flows + LNG + ice against flows + LNG on all 12 original price moves. No changes to calls or labels.
2. Primary longer comparison uses Eurostat EU27_2020 monthly natural gas imports from Norway, Algeria, Russia, Azerbaijan, Libya and UK. Subtract reported LNG from gas for each source (G3000 minus G3200 in MIO_M3), sum and divide by calendar days. This estimates gross pipeline imports, unlike Bruegel's net UK component. Require all six sources and both measures in May through August. Use all complete summers 2014–26. Omit 2019 and 2020 for missing observations. Also report the seven summers outside 2021–24 separately as a descriptive check.
3. Regional comparison uses the UK DESNZ Energy Trends 4.3 total monthly pipeline imports in million cubic metres divided by calendar days. Use 2004–26, all summers in the ice archive. UK imports alone are not an EU proxy.
4. Both longer comparisons use the same August–October European IMF price directions, calendar C, opening anomaly p − u, and pipeline direction F defined in observed-flows.md. Compare C + F/2 against C + F/2 + p − u. Strictly positive predicts higher. Omit the unavailable destination term for every month in both studies. Never fill missing diversions as observations. Report calendar separately. No alternate rules or fitting.
5. For each comparison swap ice and no-ice predictions within whole summers. Exact one-sided p is the fraction of all equally weighted sign patterns giving at least the observed paired hit advantage. Keep ties. Assumes independent summers and exchangeable paired scores under the null. Report raw p and Holm across the three comparisons. Require positive gain and adjusted p below .05. No threshold search, no inference that p is the probability the hypothesis is true.

There is no ten-summer Yamal study. [NOVATEK](https://www.novatek.ru/en/press/releases/index.php?from_24=277&from_4=27&id_4=2066&mode_20=all) shipped the first cargo in December 2017. [LNG-T3](https://doi.org/10.5281/zenodo.19571058) supplies reconstructed arrivals, not booking changes. The [Kpler diversion feed](https://python-sdk.dev.kpler.com/resources/diversions.html) advertises history from 2019 and requires access. No verified open ten-year booking-to-discharge diversion panel was identified.

## Reproduction and results

* [Eurostat nrg_ti_gasm](https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/nrg_ti_gasm?geo=EU27_2020&unit=MIO_M3&sinceTimePeriod=2010-01), updated 21 December 2026, adapted by subtracting LNG and converting monthly volumes to daily averages.
* [DESNZ Energy Trends table 4.3](https://assets.publishing.service.gov.uk/media/6b2176b4e5a4867a05ed26cf/ET_4.3_DEC_26.xlsx), December 2026, UK government data under the Open Government Licence v3.0. Month (mcm), column G.
* [IMF European gas via FRED](https://fred.stlouisfed.org/series/PNGASEUUSDM), [ice inputs](network-test.md), [original study](observed-flows.md).

Run `uv run python scripts/decade.py` from the repository. To regenerate data/pipeline-history.json from the two downloads use `uv run --with openpyxl python scripts/decade.py eurostat.json imports.xlsx` with the pinned vintage. Data may be revised.

The original comparison improved from 9/12 to 10/12 due to one changed call. The exact one-sided p was 0.50. EU gross pipeline imports alone with calendar scored 18/33 and with ice 16/33 (p = 1.00). In the seven non-overlapping summers the corresponding counts were 11/21 and 9/21. UK pipeline imports plus calendar scored 47/69 versus 44/69 with ice (p = 0.883). All Holm-adjusted p values were 1.00. Changes in source and coverage preclude a direct replication of the 83.3% with a longer series.

# Does Arctic ice improve gas forecasts?

Registered before estimating these models. The one-month signal was selected after seeing the earlier lag study. Its results and the existing ice studies are known. Exploratory reuse of 2020–25 data, no rule changes or tuning.

## Yamal mechanism

Repeat [the voyage study](yamal-lags.md) at h=1 only. Keep the 71 departure months Jan 2020–Nov 2025. Reproduce original slopes. Regress next minus current monthly EU imports of Russian LNG (million m³ gas) and TTF (€/MWh) on current Asia departures. Control for total recorded Yamal departures, calendar month and departure year indicators (including 2022), EU closing stocks, heating and cooling degree days, and daily pipeline import volume at departure. Also exclude every pair touching 2022 to isolate that crisis without assuming a constant shift. No duplicate 2022 dummy because year effects span it.

Eurostat EU27_2020 monthly inputs:
* [nrg_stk_gasm](https://ec.europa.eu/eurostat/databrowser/view/nrg_stk_gasm/default/table?lang=en) STKCL_NAT G3000 MIO_M3. Sum available current member reports where the aggregate is absent. Flag partial coverage.
* [nrg_chdd_m](https://ec.europa.eu/eurostat/databrowser/view/nrg_chdd_m/default/table?lang=en) HDD and CDD in degree days.
* [nrg_ti_gasm](https://ec.europa.eu/eurostat/databrowser/view/nrg_ti_gasm/default/table?lang=en) six-source pipeline proxy as in eu-nine.md. G3000 less G3200 for NO RU DZ AZ LY UK, summed and divided by month length. Where missing, sum reported national cells per supplier using the archived all-partner extracts. No forward fill.

Report two-sided departure-year cluster CR1 intervals, t with years minus one df. Use Bonferroni 95% simultaneous intervals over the four new slopes. Require lower imports and higher TTF with both ranges excluding zero in both panels. Few clusters, revised data, incomplete shipping coverage, overlapping market shocks and prior result selection limit interpretation. Association only.

## Direct forecast check

Fixed expanding Ridge, alpha 1 with intercept, standardize using training data only. Predict change in next month's average TTF for the 36 target months Jan 2023–Dec 2025. Start at Jan 2020 origins. Train only on outcomes through current origin month. Use current TTF, total departures, Asia count, the four controls above, an origin-2022 indicator and 12 calendar month indicators. Compare to identical fit adding only the archived seven-day opening probability anomaly for the target month (data/gas-ice.json, issued at prior month end). Retrospective as if revised monthly inputs were known at month end. Some arrive later, so no live or trading claim.

Primary metric direction (strictly positive vs flat/down). Also report MAE. Exact one-sided sign flip over three paired annual hit differences, including ties, all eight assignments. Require positive gain and p below .05 for evidence, impossible with three years. Show every call. Never merge with the previous summer IMF price study.

## Results

One extra Asia voyage was associated with −49.0 million m³ of Russian LNG imports and +€2.26/MWh in TTF. Excluding all pairs touching 2022 left 58 observations, −90.9 million m³ and −€0.42/MWh. All four simultaneous intervals include zero. These results are compatible with chance. Storage reconstruction was needed for 14 months and pipeline reconstruction for 13. The original chart row uses the six-comparison correction in the earlier study.

Both models got 16 of 36 directions right. Adding ice changed no direction and increased mean absolute error from €14.71 to €15.05 per MWh. The annual score differences were all zero, so every sign flip ties the observed statistic. A p-value of 1 does not establish equivalence.

## Replication

Use the [monthly inputs](monthly-chain.md#reproduce) plus the following Eurostat JSON files in a controls directory. Use the indicated names. Revisions may change results.

* [stock](https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/nrg_stk_gasm?stk_flow=STKCL_NAT&unit=MIO_M3&sinceTimePeriod=2020-01)
* [nrg_chdd_m](https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/nrg_chdd_m?geo=EU27_2020&sinceTimePeriod=2020-01)
* [nrg_ti_gasm](https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/nrg_ti_gasm?geo=EU27_2020&sinceTimePeriod=2020-01)

Run `PYTHONPATH=src uv run python scripts/gas_controls.py monthly_directory path/to/LNG_tanker_voyage.csv controls_directory`. [Monthly control values and coverage](../data/gas-controls.json) and [results](../web/data/gas-controls.json) are archived. Stocks use million m³ and pipeline flows use million m³ per day.

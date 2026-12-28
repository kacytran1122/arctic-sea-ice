# Nine summers of EU imports · locked 28 December 2026

Extension of [Yamal summers](yamal-summers.md), after seeing the earlier seven-summer and single-corridor results. We checked availability and reconciliation before joining the two extra summers to the price and ice panel. Reuse every prior call for 2018 and 2021–26. Do not alter a saved forecast or the historical studies.

**Data.** Reconstruct May–August 2019 and 2020 from Eurostat [nrg_ti_gasm](https://ec.europa.eu/eurostat/databrowser/view/nrg_ti_gasm/default/table?lang=en). Sum the 27 current EU members (exclude the UK throughout), separately for Norway, Algeria, Russia, Azerbaijan, Libya and the UK. For each supplier subtract LNG (G3200) from natural gas (G3000) in million m³. Divide monthly gross imports by calendar days. This is an import proxy, not metering at individual pipelines. Keep the prior seven summers from data/pipeline-history.json.

Sum reported cells only. Missing partner entries contribute nothing. Check all partners against country totals, requiring every total gas observation. If LNG total and entries are absent, assume no reported LNG. No unallocated positive residual over 0.01 million m³ allowed. Germany's May 2019 total is 1 million m³ below its partner sum (13960 vs 13961). Retain reported partner values. Check the reconstructed supplier and product sums against the 336 published EU cells across the other seven summers within 0.0011 million m³. Reject missing or negative net supplier volumes and changes to original 21 directions.

**Primary test.** Same monthly inputs, delays, ice, cargo, prices and strict direction rules as before. Across 27 August–October changes, compare the full model against the five-year calendar vote. Report paired gains and losses, the six added calls, component accuracy and exact one-sided summer-block swap p. Positive gain and p below 0.05 required. One new comparison only. Descriptively show how often prices rose and how often ice alone changed the cargo-stage direction. No alternative thresholds or selection. Modern model weights, reconstructed series, cargo definition changes and reused historical outcomes make this exploratory. Three calls per year do not create 27 independent summers.

### Total reconciliation before scoring

The first source extraction halted before price scoring because Cyprus lacks four 2019 total gas cells. Eurostat's monthly balance [nrg_cb_gasm, imports](https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/nrg_cb_gasm?unit=MIO_M3&nrg_bal=IMP&sinceTimePeriod=2019-01&untilTimePeriod=2020-12) explicitly records zero in all four. Use these published totals and require agreement within 0.01 million m³ for every other country-month across both tables. All 216 totals must be observed. No scoring rules change.

## Results and assessment

Calendar 14/27, plus pipelines 12/27, plus cargo 14/27, plus ice 16/27. The ice adjustment changed six cargo-stage directions. Against seasonality the full model corrected five and lost three. The one-sided summer swap probability was 216/512 (0.421875). The 2019 calls were all wrong under both rules. In 2020 the full forecast was right three times versus zero for seasonality. The other seven summers remain 13/21 versus 14/21. Prices rose 19 times, so a constant up call beat both models in hindsight.

The evidence does not justify using this to trade. The added years have substantial influence, the cargo measure changes definition, and the archived price target is a monthly average, not a price available for execution at issue time. Evaluate untouched forecasts against a fixed contract, including contract rolls and realistic costs, before assessing economic value.

## Reproduce

Run `uv run python scripts/eu_nine.py` from committed data. To rebuild the eight monthly inputs, append a fresh download directory. The script requests Eurostat monthly imports in MIO_M3, by month for the two reconstructed summers and by partner for verification, plus the national gas balance. Data vintage 21 December 2026. A live revision can affect reconciliation. Each pair in data/eu-rebuilt.json is [total natural gas, LNG]. The other inputs are documented in [Yamal summers](yamal-summers.md). The two older panels retain their original rules and dates.

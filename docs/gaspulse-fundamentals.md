# Dutch TTF fundamentals model

Registered before scoring. The prior return model's 601/1,051 result (57.2%) and historical outcomes are known. This is exploratory. Only future locked forecasts provide prospective evidence. Keep existing models and scores unchanged. No tuning or re-selection after evaluation.

## Information set

Use observed TTF=F trading dates from 2021 and seven subsequent closes, strictly higher versus unchanged or lower. Four physical series per forecast origin d.

* EU closing natural gas stocks, million cubic metres. [Eurostat](https://ec.europa.eu/eurostat/databrowser/view/nrg_stk_gasm/default/table?lang=en) EU27_2020, G3000, STKCL_NAT, MIO_M3. Use the calendar month three months before d (two full intervening months). Skip missing aggregates.
* Berlin-Tempelhof station 00433 daily mean temperature from [DWD](https://opendata.dwd.de/climate_environment/CDC/observations_germany/climate/daily/kl/). Sum max(18°C minus mean, 0) for d−9 through d−3. This is a local heating demand proxy.
* [ENTSOG](https://transparency.entsog.eu/) Dornum entry. Reuse the existing publication-gated change between consecutive weeks in GWh/day. Use only the latest 14-day window with updates strictly before d and ending 2–65 days before d.
* [Kystverket](https://kystdatahuset.kystverket.no/ws/swagger/index.html) LNG carrier arrivals at Melkøya, Norway, an export terminal. Sum distinct carrier arrivals per day over d−9 through d−3. Before February 2025 origins use reported ETA dates from voyage records for port 2328382. From February 2025 use first AIS detection inside the terminal area (23.592–23.610 E, 70.680–70.688 N) after two calendar days without detection for the same MMSI. Identify LNG tankers from the port records for the corresponding years. Require successful, nonempty AIS coverage for the observation interval including the two lookback days. Exclude the known November 2026 outage. No substitution with schedules during AIS gaps. These are vessel indicators, not confirmed cargo deliveries.

Archives may include revisions, coverage gaps or classifications available later. Lags are assumptions except for the pipeline publication gate. This is not a vintage-certified replay.

## Monthly search and evaluation

Generate 24 rules. For each input, compare its value with that 5, 10 and 21 complete input observations earlier, testing strict increases then strict decreases as predictors of a price rise. A false condition predicts unchanged or lower. On the first eligible origin each month rank each family's six rules by accuracy on the last 100 complete, settled origins. Break ties by the order above. Freeze the best rule per family. A strict majority (at least three of four) predicts a rise. Otherwise predict unchanged or lower. Exclude incomplete origins without changing the price clock.

Test the ensemble on eligible dates in the 1,051-origin 2022–26 archive. Use the stored 21-session return forecasts on exactly the same dates and verify target agreement. Report coverage, annual results, individual diagnostics and paired gain. Apply the [same block procedure](gaspulse-five-years.md) with seed 20261229, 10,000 draws and 21-observation blocks. Require accuracy above 57.2% and the 95% lower bound on matched gain above zero. No production replacement.

Live tracking begins during the first open issue window. Use the latest eligible snapshot once per origin, preserve monthly selections, store all four predictions, the ensemble and the contemporaneous return benchmark. Score against the same live TTF ledger as earlier experiments. Do not fill missed live forecasts.

## Findings

The fundamentals model classified 551 of 1,046 outcomes correctly (52.7%). The matched 21-session return model classified 597 (57.1%). The difference was −4.4 percentage points, with a paired 95% interval from −12.1 to +3.3. The model did not meet either threshold. Five reference dates fell outside complete AIS windows in 2026 (November 4 and December 7–10).

The four individual rule families recorded 520 correct forecasts for storage, 490 for heating, 508 for pipeline flows and 555 for LNG carriers. These are diagnostics. The initial LNG series reflects reported schedules at one export port. The later series detects terminal presence. Neither measures confirmed European cargo deliveries.

## Replication

The [historical inputs](../data/gaspulse/physical-inputs.json), [monthly selections and individual forecasts](../data/gaspulse/fundamentals.json) and [published summary](../web/data/fundamentals.json) are fixed. To verify with a Yahoo Finance TTF=F daily chart file covering 2021 through December 28 2026, run from the repository root.

```sh
uv run python -c 'from gaspulse.fundamentals import INPUTS, market, evaluate; from pathlib import Path; import json; print(evaluate(market(Path("chart.json")),json.loads(INPUTS.read_text()))[1])'
```

The optional archive builder reads the Eurostat JSON file stock, DWD station 00433 hist.zip and recent.zip, Kystverket voyage/arrivals/for-locations JSON arr for 2020–26, and aisYYYY-MM-DD responses from ais/positions/within-bbox-time for 28-day windows starting December 29 2024. See [the implementation](../gaspulse/fundamentals.py) for outage boundaries and the [live ledger](../data/observatory/gaspulse.json) for subsequent observations. A nonempty AIS response can still omit a vessel. Annual registry matching can incorporate later classification information. Monthly stock availability is assumed from the lag, without historical release snapshots.

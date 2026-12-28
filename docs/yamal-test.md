# Arctic shipping and LNG exposure test

Registered on 2026-12-28 UTC before joining the new markets to forecasts.
The broad market screen and historical ice results were known. We checked
source availability, including company ties and sample coverage. This is
exploratory. Do not tune the forecasts, dates, directions or series.

## Frozen design

Use web/public/monthly-signal.json at 5eafc5a. Use both existing models and
all 1, 3, 7 and 14 calendar day ice leads. On July 31, August 31 and September
30 in 2019–2025, compare each forecast to its archived 20-year normal. The
original replay assumes two days of data latency. These are 21 calls per
series and lead, with only seven annual blocks. Never use the outcome month
as a forecast input. The lead is for ice, not the investment holding period.

When open probability exceeds normal, predict a rise except for EU tonnes
where we predict a decline. Reverse for below normal. At equality call up.
Flat outcomes count as not up. Mechanisms are hypotheses: more route access
could benefit operators and the project, increase terminal traffic, and
divert Russian supply from Europe to Asia, raising European unit values.
Companies have other operations, long charters and geopolitical risks.

* Shipping equities: Dynagas LNG Partners (NYSE DLNG, USD), Mitsui O.S.K.
  Lines (Tokyo 9104.T, JPY). LNG project equity: TotalEnergies (Paris
  TTE.PA, EUR). Direction of first to last trading session adjusted close
  in the following local calendar month. Use Yahoo Finance daily adjusted
  closes, minimum 15 observations per month. Report direction only.
* LNG trade: Eurostat Comext DS-045409, monthly imports by EU27_2020 from
  RU, CN 27111100. Tonnes = QUANTITY_IN_100KG divided by 10. Unit value =
  VALUE_IN_EUROS divided by tonnes. Compare each with the preceding month.
  These cover all Russian origins, not just Yamal or eastbound transits.
* Shipping activity: IMF PortWatch Sabetta (port2215) tanker calls per
  calendar day, month versus preceding month. Require full daily coverage.
  Counts do not identify through voyages, cargo or charter rates.

Use a complete panel for each series. If a source cannot supply all dates,
report unavailable, do not substitute, and retain its eight comparisons as
p=1 for the multiplicity correction. Publish derived monthly directions and
retrieval details rather than vendor price histories. Stop on missing ice.

## Decision

Report hits, sample sizes, actual up counts and both constant calls. Compare
to the stronger of always up or always not up, a descriptive hindsight
hurdle, not a tradable strategy. Require strictly more hits than this
hurdle, over 50% in both 2019–2021 and 2022–2025, and a Holm-adjusted
one-sided p-value below 0.05 over all 48 combinations. For each combination
enumerate all 5,040 permutations of outcome years keeping the three months
in order, counting hit totals at least as high as observed. No pooling with
the previous test. Report every combination, including failures.

Historical associations are not causal evidence. Adjusted closes and trade
data can be revised. Year shuffling assumes comparable summers and cannot
remove changing market regimes. No trading profits, costs, risk, FX,
investability or live execution are assessed.

## Exposure evidence

* [Dynagas filing, Yamal charter began July 2019](https://www.sec.gov/Archives/edgar/data/1578453/000131786119000035/f092719dlng6k.htm)
* [MOL's Yamal carrier crossed east in 2018](https://www.mol.co.jp/en/pr/2018/18043.html)
* [TotalEnergies 2025 filing, Yamal investment](https://totalenergies.com/system/files/documents/totalenergies_form-20-f-2025_2026_en.pdf)
* [Eurostat Comext](https://ec.europa.eu/eurostat/en/web/international-trade-in-goods/database)
* [IMF PortWatch](https://portwatch.imf.org/)

## Replication

Run `uv run python scripts/yamal_test.py` with the committed
`data/yamal-directions.json`. The booleans follow the month array, true for
up. Null means unavailable. Compare web/public/yamal.json to the published file.
The directions are a frozen snapshot taken 28 December 2026 UTC.

To audit the inputs, save responses locally and pass that directory to
the script as its only argument. This prints directions without overwriting
the archive. Later source revisions may yield different values.

* For each ticker save TICKER.json from
  `https://query1.finance.yahoo.com/v8/finance/chart/TICKER?period1=1483228800&period2=1767225600&interval=1d`.
  Group timestamps in the exchange time zone.
* Save [the Comext response](https://ec.europa.eu/eurostat/api/comext/dissemination/statistics/1.0/data/DS-045409?lang=en&freq=M&reporter=EU27_2020&partner=RU&product=27111100&flow=1&sinceTimePeriod=2017-01&untilTimePeriod=2025-12) as eu.json.
* [PortWatch query](https://services9.arcgis.com/weJ1QsnbMYJlCHdG/arcgis/rest/services/Daily_Ports_Data/FeatureServer/0/query)
  with portid='port2215', July–October each year, JSON fields date,
  portname and portcalls_tanker, saved as page*.json.

## Frozen result

PortWatch returned HTTP 429 after retries including smaller requests.
The eight Sabetta comparisons are unscored and enter Holm at p=1.
Of 40 completed comparisons, five tied the better constant call and 35
fell short. None passed. For example, the 3-day ice trend call on Mitsui
got 12/21 correct, the same as always calling up. The observed direction
scores do not establish trading performance.

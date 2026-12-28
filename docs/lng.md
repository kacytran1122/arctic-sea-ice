# LNG shipping replay

Registered before joining forecasts and outcomes. The two August charter
directions and earlier studies were known during source checks. Freeze
the 24 descriptive comparisons below. Six months in two summers cannot
establish a reliable investment signal. No significance or profitability claims.

Use the monthly-signal.json ice replay from 5eafc5a. Both original and trend,
1/3/7/14 day leads, issued on the final days of July through September
2024 and 2025. Score August through October direction versus the previous
month in those years. Compare with the better of always up and always
flat/down in hindsight. Show hits out of six and both years separately.
At normal predict up. Above the stored normal predict

* lower global monthly average spot charter rate for steam turbine LNG
  carriers (shorter routes could reduce demand for vessel days), using
  the GECF reported month-on-month direction. This is not an Arc7 quote.
* more Yamal LNG voyages departing Sabetta (CHNL monthly counts).
* a higher share of departures going to Asia (Asia count divided by
  all departures, a destination mix proxy only, not confirmed reroutes).

Reverse below normal. Flat actuals count as not up. Exclude a series if
any direction is missing. No alternative specifications. Different measures
from PortWatch tanker calls. Do not pool with the earlier experiments.

## Sources

CHNL [2024](https://chnl.no/news/lng-export-from-the-yamal-lng-project-in-2024/)
graphs 1 and 3 and [2025](https://chnl.no/news/yamal-lng-export-dynamics-in-2025-2026-and-preliminary-assessment-of-post-2027-logistical-capabilities/)
graphs 1 and 3. GECF Monthly Gas Market Reports, LNG shipping sections

* [September 2024](https://www.gecf.org/Portals/0/xBlog/uploads/2025/5/12/mgmr-september-2024%281%29.pdf)
* [October 2024](https://www.gecf.org/Portals/0/xBlog/uploads/2025/5/12/mgmr-october-2024%281%29.pdf)
* [November 2024](https://www.gecf.org/Portals/0/xBlog/uploads/2025/10/15/mgmr-november-2024.pdf)
* [September 2025](https://www.gecf.org/Portals/0/xBlog/uploads/2025/10/14/mgmr-september-2025.pdf)
* [October 2025](https://www.gecf.org/Portals/0/xBlog/uploads/2025/10/20/GECFMonthlyGasMarketReport-October2025.pdf)
* [November 2025](https://www.gecf.org/Portals/0/xBlog/uploads/2025/11/17/GECFMonthlyGasMarketReportNovember2025.pdf)

## Result

Run `uv run python scripts/lng.py` to rebuild the public score file.
Its month flags mean up, ordered as rates, departures and Asia share.
The rate fell four times and stayed flat twice. Both other series rose
four times. Of 24 comparisons, six tied the baseline and 18 fell short.
These outcomes share months and are not independent experiments.

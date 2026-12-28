# Where does the Yamal hypothesis break?

Exploratory rules frozen before joining and scoring. Earlier studies, source totals and some dates are known. No model selection. Compare each calendar year 2020–25 with the preceding year. For each adjacent link below count years when the condition occurs and how many of those years have the expected outcome. Strict changes only. A flat input gives no test and a flat outcome misses. Also count years meeting every condition. No reverse predictions, pooled accuracy or statistical significance claims. Adjacent years overlap. Annual totals include months before opening, so this checks co-movement only.

1. Lower June ice concentration (equal mean of daily Kara, Laptev, East Siberian and Chukchi sector percentages on final days) and earlier first open day (June 1–November 30, calendar month/day, project satellite definition). Require complete records and an opening.
2. Earlier opening and more Yamal LNG to Asia.
3. More to Asia and less to Europe.
4. Less to Europe and lower EU27 Russian LNG imports.
5. Lower EU imports and higher Dutch TTF.
6. Lower EU imports and lower JKM minus TTF. Check both price outcomes separately against imports.

Use matched destination sources within each pair only. Never subtract tonnes from voyages or join different voyage surveys.
* 2019–20 Oxford NG171 figure 3 annual million tonnes (Asia 3.0/4.2, Europe 15.0/14.5).
* 2020–21 through 2023–24 LNG-T3 as in vessels.md, all calendar months by export start. Count recorded Yamal exports to the same five Asian destinations and Belgium, France, Spain, Netherlands, UK, Portugal and Gibraltar separately. Retain all confidence scores. Require unique IMO/start and known region. Coverage varies.
* 2024–25 CHNL direct voyages excluding Kildin in both years (Asia 41/38, Europe 227/203). For 2025 subtract the 26 and 3 onward shipments from 64 and 206. Neither destination nor port call proves final consumption, route taken or a changed booking.
* Eurostat EU27_2020, RU, G3200, MIO_M3, nrg_ti_gas 2019–24, sum all twelve published nrg_ti_gasm values for 2025 pending annual release. Import volume proxies availability. ACER item 1220 as in acer-spread.md, arithmetic means of 12 monthly EUR/MWh observations each year, compare unrounded. Publish price changes only.

## Evidence and replication

The complete pattern occurred in zero of six changes. Less ice preceded an earlier opening in 2/4 cases. Of three earlier openings, two coincided with more Asia-bound LNG. Of three increases to Asia, only 2020 coincided with a decline to Europe. Recorded voyages to both regions rose in 2021 and 2023. Lower Europe-bound shipments coincided with falling EU imports in 2/3 cases. In the three years of lower imports, TTF rose twice and JKM minus TTF fell once. The 2020 comparison followed the physical sequence but TTF fell and the spread rose. Only four years began with lower ice. The six changes are not six forecasts or independent experiments.

Save these files in one directory. Run `PYTHONPATH=src uv run python scripts/yamal_chain.py directory path/to/LNG_tanker_voyage.csv` with the [LNG-T3 export file, Chuanlong Zhou, CC BY 4.0](https://zenodo.org/records/19571058). The adaptation counts exports by year and destination. Compare only within a column of the dashboard. 2020 and 2024 appear in two sources each.

* [annual](https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/nrg_ti_gas?partner=RU&geo=EU27_2020&siec=G3200&sinceTimePeriod=2019) and [RU](https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/nrg_ti_gasm?partner=RU&sinceTimePeriod=2018-01&unit=MIO_M3) from Eurostat. Both can be revised.
* [acer](https://aegis.acer.europa.eu/chest/dataitems/1220/view) HTML. Use the corresponding version of data/daily.csv from the repository.
* Fixed readings from [Oxford figure 3](https://www.oxfordenergy.org/wpcms/wp-content/uploads/2021/07/Is-Russian-LNG-a-Threat-to-Russias-Pipeline-Gas-in-Europe-NG-171.pdf#page=19), [CHNL 2024](https://chnl.no/news/lng-export-from-the-yamal-lng-project-in-2024/) and [CHNL 2025](https://chnl.no/news/yamal-lng-export-dynamics-in-2025-2026-and-preliminary-assessment-of-post-2027-logistical-capabilities/) are in the script.

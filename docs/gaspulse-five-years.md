# Seven-session TTF check

Frozen before scoring. The 52.4% historical result (176/336) and other horizons are known. This is an exploratory extension. It cannot be a blind replication. Keep the original replay, model and live calls unchanged.

Use the [joint rules](gaspulse-combined.md) with training origins starting January 2021. Score seven observed TTF sessions ahead for origins in January 2022 through December 2026, limited to settlements by December 28. Keep the 160 completed training pair minimum, expanding fit, calendar baseline, feature standardization and date intersection. Fit both models on identical rows. Ignore missing predictors without dropping price sessions. Never train on an unsettled outcome.

Keep the original five inputs from April 2024. Before that boundary, extend the same economic signals with public archives as follows. These proxies differ from the live inputs. No alternate specifications or tuning after scoring.

* Use the same NASA GIBS processing and boxes for Westland lights and Ludwigshafen heat. For lights use Suomi NPP VIIRS until NOAA-20 begins March 25 2024. Keep NOAA-20 I5 heat throughout.
* Use Kystverket Hammerfest anchorage events for areas 7010–12 through February 2024. Count distinct ships classified as LNG Tanker with a completed event of at least 30 minutes on its recorded end date. Count no recorded event as zero in returned annual archives. No inferred occupancy before an event ends. This assumes archive coverage and can miss unclassified ships. From March 2024 use the existing slow AIS position method. Keep the original seven-day window and three-day lag for imagery and shipping.
* Use archived NOAA GFS 1 degree 100 m wind at 54 N 8 E, valid noon UTC next day, 48-hour minus 72-hour speed in km/h. The original series from April 2024 averages hourly revisions. Use the same [ENTSOG](https://transparency.entsog.eu/) gate, requiring published updates before the origin, for the same Dornum entry.
* Archive processing and retrospective corrections can differ from what was accessible at the time. This is not a certified vintage test.

Report joint and seasonal accuracy, gain in percentage points and eligible counts by origin year and overall. Show the earlier subset settling before July 18 2025 separately. The full window overlaps the original test. For the original, earlier and full panels show 95% percentile intervals on accuracy and paired gain by circular moving-block bootstrap (21 consecutive scored origins per block, truncate to sample length, 10,000 draws, NumPy default_rng seed 20261229 for each panel). Require a lower bound above 50% for evidence over an even coin and above zero for evidence over seasonality. Also report the always-up and always-flat/down rates. Intervals describe observed hit sequences, not model selection or all sources of uncertainty. No profitability claim.

## Results

The five-year model made 533 correct calls in 1,051 attempts (50.7%). The calendar model made 516 (49.1%). The 95% intervals include both 50% accuracy (44.6–56.8%) and zero improvement (−3.1 to +6.7 points). Always calling flat or down got 568 right (54.0%). There is no clear evidence of useful predictive skill.

| Forecast origins | Calls | Five signals | Seasonal | Gain in points | 95% interval for gain |
|---|---:|---:|---:|---:|---:|
| Original, Jul 2025–Dec 2026 | 336 | 52.4% | 44.6% | +7.7 | −1.5 to +18.5 |
| Earlier, Jan 2022–Mar 2025 | 715 | 47.3% | 46.4% | +0.8 | −5.3 to +7.3 |
| Extended, Jan 2022–Dec 2026 | 1,051 | 50.7% | 49.1% | +1.6 | −3.1 to +6.7 |

Compute gains from counts before rounding. The extended model uses more training history, so its late predictions can differ from the original. No eligible pipeline input from March 7 through July 17 2025. The early LNG proxy was zero throughout 2021, when [Hammerfest was shut](https://www.equinor.com/news/20220601-production-start-up-at-hammerfest-lng). A zero can also mean an unrecorded visit.

## Reproduce

Run `uv run python -m gaspulse.extended /path/to/chart.json` with a [Yahoo Finance TTF=F](https://finance.yahoo.com/quote/TTF%3DF/history/) daily chart response spanning 2021 through December 28 2026. The archived features are in [early.json](../data/gaspulse/early.json) and [features.json](../data/gaspulse/features.json). The [per-call log](../data/gaspulse/seven.json) and [summary](../web/data/seven.json) omit price levels. Running `uv run pytest tests/test_extended.py` checks the summary from the saved calls without external data.

Optional feature rebuild with `uv run --with eccodes python -m gaspulse.extended chart.json early-cache original-cache`. See [extract](../gaspulse/extended.py) for cache layout. The original cache follows [the signal specifications](gaspulse.md). Early cache inputs include the following.

* [NASA GIBS](https://worldview.earthdata.nasa.gov/) daily PNG tiles gYYYY-MM-DD and fYYYY-MM-DD with the same coordinates and zoom as the original. Use VIIRS_SNPP_DayNightBand_At_Sensor_Radiance for early lights.
* [NOAA GFS](https://noaa-gfs-bdp-pds.s3.amazonaws.com/index.html) 12 UTC pgrb2.1p00 files f048 and f072. Save the UGRD and VGRD 100 m messages in wind/YYYY-MM-DD-48 and -72 by run date.
* [Kystverket](https://kystdatahuset.kystverket.no/ws/swagger/index.html) annual anchorage responses a2020 through a2023 plus a2024 in the original cache. [ENTSOG](https://transparency.entsog.eu/) annual physical flow responses p2021 through p2023.

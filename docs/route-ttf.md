# Route ice and one-month Dutch TTF

Frozen before fitting or scoring this comparison. Previous results and 2026 prices are known. No tuning. Reuse the [extended replay](ttf-gap-audit.md), including release gates, labels, standardization, Ridge, accuracy and one-sided paired year test. Compare the same 131 scored targets from 2015–2025. Keep June 2016 excluded and use exactly the earlier eligible training months from 2012 so the no-ice baseline stays identical. If evidence is unavailable, report gaps. Report January–November 2026 separately as a retrospective extension. December waits for the next GME spot release. Do not count historical replays as live.

Replace Arctic extent with year-on-year change in the fraction of classified marine cells marked sea ice on the 15th of the same lagged month (two calendar months before target). Use the U.S. National Ice Center [IMS daily operational analysis](https://nsidc.org/data/g02156/versions/1), 4 km ASCII, class 3 over classes 1 and 3. Use only charts with header processing dates within two days of chart date. Allow seven days after the later date before use. This is an availability assumption for a daily operational product. Neither exact original distribution times nor absence of subsequent corrections can be certified. No retrospective climate grids. One snapshot per month, not a monthly mean.

Fixed Sabetta to Bering corridor via Vilkitsky, Sannikov and Long straits. Use cells within 35 km of points sampled every 0.02 degree or closer along these (latitude, east longitude) line segments. This represents the route, not an observed ship track or navigability test.

    71.3 72.1, 73 73, 74.5 77, 76.8 95, 77.9 104, 77.5 110, 75 125, 74.4 138, 74.5 142, 73.5 152, 71 170, 69.6 179, 68.5 185, 66 191

For the prospective log, lock a January 2027 direction pair now with the latest eligible November inputs and labels available at issue. Future calls use the last UTC day of the previous month. Never overwrite a saved call. Check for new GME reports daily. Only score after the published outcome, with manual source verification before entering new prices. Daily JKM spread calls are independent.

## Results and operations

The matched replay got 71 of 131 with route ice versus 70 without (6 improvements and 5 losses, p = 0.50). January to November 2026 gave 6 of 11 for both. The 2026 forecasts are reconstructed. The first prospective issue is January 2027. These data do not establish incremental predictive power.

Run `uv run python scripts/ims_route.py /path/to/cache` to reproduce the 2011–26 ice sample from the NSIDC archive. U.S. National Ice Center (2008), IMS Daily Northern Hemisphere Snow and Ice Analysis, G02156 v1, [DOI](https://doi.org/10.7265/N52R3PMC). The ledger contains compressed source hashes, processing dates, conservative eligibility dates and cell counts. Run `uv run python scripts/route_ttf.py` for both replays.

The scheduled monitor checks the [GME archive](https://gme.mercatoelettrico.org/Home/Newsletter) twice daily. For a new issue verify the monthly Dutch TTF spot row (December column in January, exclude annual or forward values). Append the observation month, price, verified date and source page to data/route-gas.json and the M−1 percentage for September. Rerun the replay script for the December 2026 result and commit the ledger and result. Never change a saved call. The next check scores eligible calls and flags outstanding reviews. Missing verification can block the next issue. Daily spread scores cannot settle monthly TTF calls.

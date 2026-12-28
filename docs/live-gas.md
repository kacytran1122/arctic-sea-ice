# Prospective gas check · 28 December 2026

Question: does unexpectedly easy eastbound passage predict higher European gas prices, as it might if Asia draws away cargoes? No tuning against outcomes. This extends the seasonal study and does not replace its original preregistered tests.

Freeze once per UTC issue day when that day's nonfallback seven-day Ice trend probability is available. Subtract the usual opening probability for its target (prior 20 calendar years, ±7 days, Feb 29 mapped to Feb 28, final observations at least eight days old, add one open and one closed). Add this anomaly to the calendar vote, with no fitted weights. Both calendar alone and calendar plus ice predict up only when strictly positive. Equal prices count as down/flat.

* Primary extension: issue on the last UTC day of each month for next month versus issue month, IMF European gas via FRED PNGASEUUSDM, first observed pair after target month ends. Vote is the mean of +1 for rises and −1 otherwise over the same five prior annual transitions. Require all five. Report August–October target months separately as primary. Other months exploratory.
* Exploratory daily monitor: German THE day-ahead from Bundesnetzagentur. Use the latest quote strictly before issue day, at most seven days old. Compare to first available quote dated target day through five days later, after its quote date. Vote as above using available matching calendar dates one to five years earlier, same windows, at least two pairs. No backfilling missed issues. The observed start can lag issue, so this is not a simulated execution price.

Compare paired direction accuracy and number of disagreements. Never overwrite issues or settlements. Unresolved or missing data do not score. Weekly windows overlap. No significance or profit claim. An interactive routing and replacement-cost scenario is illustrative only and cannot influence these calls.

## Interactive stress test

This separate exercise asks how much extra it could cost to cover diverted cargoes. No forecast uses the sliders. Gas checks run at the four scheduled observatory refreshes. The [German regulator](https://www.bundesnetzagentur.de/DE/Gasversorgung/aktuelle_gasversorgung/_svg/Gaspreise/Gaspreise.html) publishes on working days. The start date, last quote and attempted check may differ. An unavailable chart suspends new German calls and settlements. The [IMF series](https://fred.stlouisfed.org/series/PNGASEUUSDM) is polled daily. Both series may be revised.

The grid uses observed NOAA/NSIDC concentration classes. PolarRoute SDA speeds at class midpoints assume 1 m thickness and density 900 kg/m³. Perturb concentrations by −20, 0 or +20 percentage points, clipped at zero, with cells above 80% inaccessible. Sum half-cell travel times along the fastest four-neighbour path. This is independent of the study's stricter definition of open water. No actual LNG carrier, icebreaker, current, bathymetry or voyage scheduling is modelled.

PyPSA-Eur's gas input builder filters the May 2024 Global Energy Monitor tracker. Keep operating German terminals only and convert using 1649.224 MW/Mtpa. The resulting 24.87 GW is a historical nameplate estimate. In a one-bus PyPSA optimisation, each feasible diversion adds 1 TWh of replacement demand over 720 hours. Terminal headroom costs one unit, backup costs 1.3. Multiply backup TWh by 0.3 and the displayed German EUR/MWh quote to get million euros of premium. These assumptions are illustrative. The quote is held fixed across historical maps. This is neither a historical cost estimate nor a full European equilibrium model.

### Rebuild the offline coefficients

Routine deployment uses committed data/simulation.json. For the optional offline rebuild use Python 3.12 with PyPSA 1.4.0, highspy 1.16.1, openpyxl, the repo package, [PolarRoute](https://github.com/bas-logist/PolarRoute/tree/3909f13e5c03a283393f14fa52decf8c2a08a9ce) installed from a checkout named polar and [PyPSA-Eur](https://github.com/PyPSA/pypsa-eur/tree/d2824381b76b30d3a2ad8049d51a3c46089752fb) named eur with its gas input dependencies. In their parent directory save [GEM](https://data.pypsa.org/workflows/eur/gem_europe_gas_tracker/may-2024/Europe-Gas-Tracker-2024-05.xlsx) as gem.xlsx and [the grid](https://noaadata.apps.nsidc.org/NOAA/G02202_V6/ancillary/G02202-ancillary-psn25-v06r00.nc) as grid.nc. Run `PYTHONPATH=eur python /path/to/repo/scripts/build_simulation.py`. Run `uv run seaice site` from the repo to rebuild the paths and dashboard.

## Additional one-day check · 28 December 2026

Start today in a separate archive. Use the same German rules, replacing the seven-day horizon everywhere with one calendar day, including the saved Ice trend input, seasonal reference and historical votes. First subsequent quote on or after target through five days later, evaluated only after its date. Report separately. Never overwrite a weekly call. This exploratory check uses the existing Ice trend model and is independent of the offline network study.

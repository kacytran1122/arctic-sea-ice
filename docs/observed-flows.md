# Measured imports and Yamal deliveries · locked 28 December 2026

Exploratory replay on previously studied outcomes. No simulated capacity, assumed diversion count or hypothetical backup costs. Use all 12 overlapping August–October targets in 2021–24. No alternative windows or reweighting after scoring. Missing data stop the study.

Inputs for target month t use only completed months t−2 and t−3, leaving a full intervening month before the target. Compare mean daily EU pipeline imports in t−2 against t−3. Use the sum of Norway, Algeria, Russia, Azerbaijan, Libya and net UK flows in million cubic metres per day, excluding LNG, without counting Russian routes twice. Require every day. Compare the fraction of Yamal export voyages arriving in Asia in those same two months, by end date. Use every confidence score, unique IMO and start date, and the five destinations fixed in docs/vessels.md. Require nonempty months. Arrival shifts are a proxy. No original bookings or confirmed diversions are in these files.

Use the fixed seven-day-of-month opening probability p and seasonal normal u from the [Chronos ice transfer](network-test.md) and the same five-year calendar vote C. Define F as +1 for declining pipeline imports, −1 for rising, zero for ties. Define A as +1 for increasing Asian arrival share, −1 for declining, zero for ties. Use differences of exact fractions.

* Primary comparison isolates the contribution of ice. Compare C + (F+A)/2 with C + (F+A)/2 + p − u. Report calendar alone and C + p − u as references on identical months. Predict higher strictly above zero. Compare IMF European gas price in t with t−1. Report accuracy, paired wins and losses and all four summer totals. Four summers cannot establish reliable skill.
* Mechanism diagnostic only. Does p > u predict a rise in the Asian share of Yamal departures in t versus t−1? Use the archived start-date series in data/yamal-voyages.json. Destination labels on these voyages may be known only later and never enter a price call as target-month features.

This reconstruction uses revised observations and retrospective vessel classifications. It cannot establish real-time availability, the cause of destination changes, confirmed rerouting or investment returns.

Sources include the [Bruegel European natural gas imports dataset](https://www.bruegel.org/dataset/european-natural-gas-imports) (ENTSOG, [daily chart download](https://beach.bruegel.org/graphs/downloads/gas-imports-daily)), Chuanlong Zhou's [LNG-T3](https://doi.org/10.5281/zenodo.19571058) (CC BY 4.0, adapted to arrival counts), and [IMF via FRED](https://fred.stlouisfed.org/series/PNGASEUUSDM).

## Results and reproduction

Across four summers the calendar and the flow-plus-destination rule each called all 12 months higher, getting nine right. Adding ice to either changed only September 2024, correctly calling a fall. Ice got one of 12 Asia-share directions right. The data do not support the proposed diversion mechanism.

Run `uv run python scripts/observed_flows.py` to reproduce the dashboard with the committed monthly inputs. To reconstruct those inputs, append paths to the Bruegel daily chart JSON and LNG_tanker_voyage.csv in that order. The chart may be revised. The 492 days and 258 arrivals count distinct input months from May through August in each summer, not independent forecast trials.

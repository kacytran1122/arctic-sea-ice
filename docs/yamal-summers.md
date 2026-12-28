# Yamal across nine summers · 28 December 2026

Prespecified after checking coverage and cargo counts, before joining them to prices. Prior ice, cargo and pipeline results were known. This is a new exploratory count-based test, not a replication of the four-year arrival-share study. No rule changes after scoring.

Use all August–October IMF European gas targets in 2018–26. For target t compare t−2 with t−3 (May–August inputs). Use sign of monthly change in the recorded count of Yamal Asia-bound or eastern NSR shipments, A. Use sign of the decline in daily-average pipeline volume, F. Ties zero. Never compare shipment levels across summers. No cargo bookings, price observations or route reports from the target month enter the prediction. Sources were published later and may be revised.

* Primary all-nine panel: Norway to the Netherlands (an EU importer), Eurostat nrg_ti_gasm NL from NO, MIO_M3, natural gas G3000 less LNG G3200 divided by calendar days. This is one corridor only.
* Broader EU check: use the locked six-source EU gross pipeline series in data/pipeline-history.json. Summers 2018 and 2021–26 only. Missing 2019–20 stay missing. Never splice the two panels.
* For each panel score C, C+F/2, C+(F+A)/2, C+(F+A)/2+p−u, strictly positive predicts a rise versus the preceding monthly price. C, p and u from docs/observed-flows.md. Compare the full forecast against C+F/2 to isolate the added Yamal and ice signals together. Show each stage. Use the exact whole-summer swap test in docs/decade.md, one-sided and Holm-adjusted across two panels. Require positive gain and adjusted p below .05. No trade, causal or real-time claims.

## Fixed cargo inputs

May, June, July and August in order. This mixed-source proxy is not a census of all cargoes. It does not identify changed bookings. Counts refer to voyages or carriers, not tonnes.

* 2018–20: [Oxford Institute for Energy Studies, NG 171, figure 21, p. 30](https://www.oxfordenergy.org/wpcms/wp-content/uploads/2021/07/Is-Russian-LNG-a-Threat-to-Russias-Pipeline-Gas-in-Europe-NG-171.pdf#page=34), Kpler chart of Yamal LNG carriers navigating the NSR. 0/2/1/0, 0/1/3/4 and 2/3/5/9. Navigation month may differ from departure.
* 2021–23: [Zhou LNG-T3](https://doi.org/10.5281/zenodo.19571058), CC BY 4.0, adapted using the same AIS export start dates, terminal, unique IMO/start date and five Asian countries as docs/vessels.md. No filter on reconstructed distance. May include non-NSR destinations via a southern route. An observed month with no Asia matches counts zero. Missing months fail.
* 2024: [CHNL Graph 3](https://chnl.no/news/lng-export-from-the-yamal-lng-project-in-2024/), Asian departures 0/2/7/11.
* 2025: May zero direct Asia in [CHNL Graph 3](https://chnl.no/news/yamal-lng-export-dynamics-in-2025-2026-and-preliminary-assessment-of-post-2027-logistical-capabilities/). June–August 1/5/5 from [CHNL destination table](https://chnl.no/wp-content/uploads/2025/09/LNG-by-each-month-pic-2.png). Prefer the explicit port table for June, where the annual graphic omits the single Asian voyage. Exclude Kildin transshipments.
* 2026: Bellona Sabetta reports for [May](https://etc.bellona.org/2026/07/09/monthly-highlights-from-the-russian-arctic-may-2026/), [June](https://etc.bellona.org/2026/08/07/monthly-highlights-from-the-russian-arctic-june-2026/), [July](https://etc.bellona.org/2026/09/08/monthly-highlights-from-the-russian-arctic-july-2026/), [August](https://etc.bellona.org/2026/10/14/monthly-highlights-from-the-russian-arctic-august-2026/). Direct eastern Asia 0/2/8/8. May zero inferred from the reported European and Kildin movements and the first eastbound cargo being from Arctic LNG 2, a different project. Exclude Arctic LNG 2.

## Results and reproduction

The nine-summer corridor check scored 14/27 for seasonality, 8/27 after adding the pipeline movement, 13/27 with Yamal counts and 14/27 with ice. The broader EU panel scored 14/21, 11/21, 13/21 and 13/21 respectively. Versus the pipeline baseline the two raw p values are 0.0625 and 0.25, adjusted 0.125 and 0.25. Neither full forecast beat seasonality. This study cannot isolate confirmed diversions, causal effects or profits.

Use `uv run python scripts/yamal_summers.py` with the committed inputs. To regenerate the new monthly inputs append paths to the [Eurostat Norway import JSON](https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/nrg_ti_gasm?partner=NO&unit=MIO_M3&sinceTimePeriod=2018-01) and LNG_tanker_voyage.csv, in that order. Extracts can be revised. See [EU pipeline definitions](decade.md), [IMF via FRED](https://fred.stlouisfed.org/series/PNGASEUUSDM) and [ice probabilities](network-test.md).

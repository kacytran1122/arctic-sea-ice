# Can ice flag slow deliveries?

Frozen before scoring. We already know the Aeolus dates. This is a separate exploratory replay. Keep the 34 missing arrival records from [the 2026 duration test](yamal-duration.md) at 36997bc. Never pool the tests. Exclude June and the provisional berth match. Do not tune thresholds or try variants.

Require a dated Sabetta departure and a separate public report of actual Yamal LNG delivery or discharge naming the same carrier, dated receiving terminal and country. Verify identity by IMO and ship name including any documented alias. Require unique linkage without conflicting cargoes or an intervening reload or transfer. Allow intermediate port calls when the same ship delivers the original cargo. Reject an ETA, a port entry alone, a loading date alone, an ambiguous departure or an aggregate count. Record calendar dates as reported. Missing stays unknown.

Measure days from departure to reported delivery. Apply the locked ice-impact.md signal on departure using the same final satellite history and lags as yamal-duration.md. The seven-day opening probability below normal triggers an alert. Use the fixed 2020–24 arrival-based LNG-T3 reference for the same destination country within ±31 days of departure season, at least three prior trips. Flag a long interval strictly above that median plus two days. Delivery can include waiting and unloading. This proxy cannot validate arrival detection or measure contractual delay.

Report matched and scored counts, detected / slow, false alarms / ordinary, correct calls versus always ordinary. Empty denominators are unavailable. No significance claim for one season.

## What we found

[Run the replay](../scripts/yamal_delivery.py) with `uv run python scripts/yamal_delivery.py`. [All 34 records](../web/data/yamal-delivery.json) include 33 unmatched names and one scored shipment. The original arrival records stay unchanged.

[Aeolus, IMO 9958298](https://rynda.io/vessels/9958298-aeolus) left Sabetta on October 26 and called at Yeosu on November 10. [Urgewald's Kpler analysis](https://www.urgewald.org/en/media/eus-bill-russian-arctic-lng-set-reach-eur103-billion-30-days-until-import-ban) identifies the same ship delivering Yamal LNG at Yuedong on November 13. [LNG Shipping News](https://lngjournal.com/index.php/component/jdownloads/send/145-2026/2593-344-lng-shipping-news-dec-3?Itemid=0#page=4) repeats the report. Count it once. [Bellona](https://etc.bellona.org/2026/12/09/monthly-highlights-from-the-russian-arctic-october-2026/) identifies the October departure cohort. [CREA](https://energyandcleanair.org/october-2026-monthly-analysis-of-russian-fossil-fuel-exports-and-sanctions/) and [CHNL](https://chnl.no/news/yamal-lng-export-dynamics-in-2025-2026-and-preliminary-assessment-of-post-2027-logistical-capabilities/) did not supply another linked pair for this cohort.

18 days vs a 21.5-day arrival median. Slow requires over 23.5 days. The ice signal was below normal, so the only alert was false. Ice got 0/1 correct and the seasonal median got 1/1. Zero slow cases means no detection rate. One selected shipment cannot establish predictive value.

## Reproduction note

The archived Apple Silicon fit gave 0.55% for opening in seven days. The [Linux check](https://github.com/kacytran1122/arctic-sea-ice/actions/runs/52292308051) gave 0.63% with the same rules. Both fall below 1.66%. The page reports the archived run. The exact probability varied across environments. The automated check verifies each fit against the unchanged normal and requires the resulting alert, outcome, score and all other fields to match exactly.

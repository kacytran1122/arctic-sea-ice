# Can we remove false alarms without missing slow trips?

Locked before scoring the filter. Exploratory since the previous aggregate and voyage results are public and input coverage was inspected. No refits, alternative cutoffs or sample changes.

Replay the 59 departure calls in web/public/ice-impact.json unchanged, including suspect durations. See [the original labels](ice-impact.md). The target is ≥15 of 17 unusually slow trips (88.2%) with fewer than 22 false alarms on 42 ordinary trips. Report precision and an exact one-sided sign flip on paired net correct calls grouped by departure summer. Four summers are inadequate for validation. No booked ETAs in [LNG-T3, Zhou et al.](https://doi.org/10.5281/zenodo.19571058) (CC BY 4.0, subset and derived labels). Destination is known retrospectively.

Keep each ice alert unless ALL of these conditions hold. This is one conservative heuristic for testing, never a navigation threshold.

* IMO is on the [15-ship Yamal Arc7 list, p. 6](https://www.urgewald.org/sites/default/files/media-files/24042_Arc7_briefing_urgewald_English.pdf). Assume design class stable. All others unverified for Arc7.
* Daily ice thickness below 0.50 m, eastward surface current greater than −0.10 m/s (no strong head current) and mean hourly 10 m wind speed below 8 m/s, two UTC days before departure at 78°N 104°E near Vilkitsky Strait. Missing values keep the alert. Never infer zero from masked ice. Use [Copernicus Marine GLORYS12](https://data.marine.copernicus.eu/product/GLOBAL_MULTIYEAR_PHY_001_030/description) and [ERA5 via Open-Meteo](https://open-meteo.com/en/docs/historical-weather-api) (CC BY 4.0). Revised fields proxy conditions, unavailable as such in real time. One point cannot represent a whole voyage. Actual route unknown.
* No selected icebreaker report in the prior 1–30 days. Use this as a caution flag for difficult passage, never infer an assigned escort or no escort. Sparse manually collected reports, one per summer, including plans and non-LNG activity. Publication dates and names follow.

| Published | Icebreaker and vessel |
|---|---|
|2021-06-14|[Yamal, planned for Nikolay Urvantsev](https://www.thebarentsobserver.com/arctic-lng/ships-set-out-on-transarctic-voyage-as-spring-comes-to-northern-sea-route/110544)|
|2022-07-10|[Sibir, Ice Eagle (oil)](https://www.thebarentsobserver.com/industry-and-energy/two-aging-oil-tankers-are-breaking-their-way-through-arctic-seaice/140714)|
|2023-06-09|[Sibir and Arktika, Fedor Litke](https://www.thebarentsobserver.com/arctic/two-icebreakers-escort-gas-tanker-in-first-summer-shipment-on-arctic-route/114311)|
|2024-06-24|[Sibir, Eduard Toll](https://arctic-lio.com/start-of-eastbound-voyages-on-the-nsr-in-2024/)|

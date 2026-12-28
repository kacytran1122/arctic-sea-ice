# Historical AIS coverage and replay

Frozen before matching positions. Start with the 33 unmatched ship-months in web/data/yamal-delivery.json at 95c7b35. Report coverage, not a new forecast rule. Search public archives for timestamped vessel positions from July through November 2026. Record geographic and date gaps. Screen by IMO or full vessel name. Retain only verified identities and coordinates, deduplicate repeated messages and require an independently dated departure and a consistent eastbound voyage before attributing a track to a shipment. A partial route can illustrate only its observed segment. Break lines for gaps over 30 minutes or implied speed over 30 knots. Never join ports across missing positions. Do not fill coordinates with a simulated route.

Use the existing yamal-duration.md criteria, unchanged ice predictor and historical reference for actual terminal arrivals. Require an independently linked terminal date. Never infer arrival from a strait crossing, last AIS ping or port geofence. Dated deliveries belong only in the separate yamal-delivery.md test. Report unavailable detection with no slow trips.

## 2026 coverage audit

The [NOAA archive](https://noaaocm.blob.core.windows.net/ais/csv2/csv2026/index.html) is US coastal data. We sampled three complete days, July 15, August 15 and September 30. No October or November days were examined. Across 28,834,650 records there were no matches for the 16 names or IMO numbers, and no messages from any vessel at 64–68° N and 165–180° E or W. This is a coverage check. It cannot establish that any ship was absent. Other dates, unlabelled broadcasts and alternate names may be missed.

[Global Fishing Watch](https://globalfishingwatch.org/platform-update/changes-to-vessel-track-downloads-and-vessel-level-api-4wings-reports/) paused track downloads. [Voyage Radar](https://aisvesseltracker.com/vessel/georgiy-ushakov-mmsi-477310200-imo-9750749#portcall) showed a December call for Georgiy Ushakov and required an upgrade for full history. Neither yielded usable tracks here.

Of 33 outstanding shipments, 18 have possible departures from the existing port audits. None has independently verified endpoints. No routes or detection rate can be reported. Aeolus remains a separate delivery observation.

Download the three files linked in [the report](../web/data/ais-screen.json) to a separate folder. Reproduce with Python 3.14 for standard-library Zstandard support.

```sh
uv run --python 3.14 python scripts/ais_screen.py /path/to/sample/ais-*.csv.zst
```

Review any candidate messages before publication. Matching a name alone is insufficient.

## Season extension protocol

Before the extended scan, freeze the same vessels, test and exclusions. Check all 153 dates from 1 July through 30 November 2026 against the archive index. Scan every published daily file in that interval, recording unavailable or failed dates separately. Count broadcasts, Bering area rows and raw identity candidates by date. Cross-check additional free satellite sources against the same criteria. Do not pool delivery dates with verified arrivals or use AIS silence as an outcome.

## Separate port visit comparison

Gaspeil displays Global Fishing Watch satellite-derived visits. Fedor Litke's September 30 Sabetta visit and October 19 Taichung visit were visible before this rule. No other Gaspeil ship results or forecasts were checked. For all 33 ship-months, retain the existing departure leads. With exactly one departure date, take the first subsequent named Asian port visit published by Gaspeil for the same IMO within 45 days through November 30. Require a Sabetta event starting within three days before or on that departure, and no intervening port, return or competing departure. Reject unnamed anchorages and same-day destination ambiguity. Compare the visit day to the old arrival median plus two days using the unchanged country, history, ice and baseline rules. Exclude cases lacking history. Report separately as exploratory time to port, never as terminal arrival, confirmed delay, verified route or validation of 88%. If none qualify, report coverage alone. Port markers denote reported places only.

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

## Port visit findings · December 28, 2026

We checked the public Gaspeil vessel page for each of the 16 IMOs in [the roster](../web/data/ais-screen.json). For example, [Fedor Litke](https://www.gaspeil.nl/radar/schip/9768370) and [Georgiy Brusilov](https://www.gaspeil.nl/radar/schip/9768382). Each record can be checked at https://www.gaspeil.nl/radar/schip/ followed by its IMO. Pages roll forward. The earliest visible in-season event was September 29. No July or August satellite event coverage can be inferred from this sample. Gaspeil's displayed hourly coastal archive did not supply eastbound vessel paths.

The [113 dated events](../data/yamal-visits.json) include repeat calls, anchorages and returns and cover the period through November 30. Rows contain reported day, port label and country code. We translated unnamed anchorage labels, omitted berth flags and hours, and sorted by date. Events via Gaspeil, powered by [Global Fishing Watch](https://globalfishingwatch.org/), [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). For noncommercial research. Direct track downloads are [paused](https://globalfishingwatch.org/platform-update/changes-to-vessel-track-downloads-and-vessel-level-api-4wings-reports/).

We used the existing UTC departure date and the reported visit day. The two anchored locations off Korea on October 23 for Georgiy Brusilov (34.60° N, 127.97° and 127.99° E) overlap at map scale. The map shows the first longitude as a single symbol. No anchorage counts as a receiving port. A coded place such as Chn-1967 blocks a later port from being the first named visit, as with Boris Vilkitsky. The September Georgiy Ushakov visit corroborates a previously provisional call and is outside these 33.

The chart shows port reference locations, not vessel coordinates. Sources include [Sabetta](https://msi.admiralty.co.uk/NoticesToMariners/DownloadFile?batchId=61258683-655d-4c12-82a5-aa06cfdedcc2&fileName=28+Amendments+to+ADMIRALTY+Sailing+Directions%2C+2026.pdf&frequency=Annual&mimeType=application%2Fpdf#page=114), [Taichung](https://tc.twport.com.tw/fapi/AttFile?id=3671&type=AttFile#page=1), [Zhoushan](https://www.wilhelmsen.com/contacts-locations/locations/asia/china/ports/zhoushan/) and Natural Earth 1:50m land. The Sabetta inset has a different scale.

| Ship | Departure | Visit | Days | Slow above | Ice alert |
| --- | --- | --- | ---: | ---: | --- |
| Fedor Litke | Oct 1 | Taichung, Oct 19 | 18 | 20 | No |
| Georgiy Brusilov | Oct 9 | Zhoushan, Oct 30 | 21 | 20.5 | No |

Both the model and the seasonal baseline classified one of two correctly. The model missed the sole slow interval. That call is sensitive to day boundaries. The proxy includes possible waiting and intermediate stops, depends on knowing the destination and uses a historical terminal-arrival reference. It cannot establish cargo discharge, delay, causation or trend. The other 31 are unscored. No new verified terminal arrival pairs. Run `PYTHONPATH=src uv run python scripts/yamal_visits.py` to reproduce the [separate result](../web/data/yamal-visits.json).

## Season archive results · December 28, 2026

All 153 dates were checked against the [NOAA daily index](https://noaaocm.blob.core.windows.net/ais/csv2/csv2026/index.html). Every daily file from July 1 through September 30 was processed. The 61 October and November daily URLs each returned HTTP 404. The [season report](../web/data/ais-season.json) includes the three original sample dates once each. Each date stores total records, Bering area records and unique candidate messages in that order. Null means unavailable.

Across 92 files we read 876,782,683 records. Zero in the Bering box and zero candidates by full normalized name or IMO. The scan misses unidentified and renamed vessels. It does not establish absence or provide a continuous track. The two Gaspeil matches are independent of the NOAA archive. No interpolated route or sailing time was used.

To reproduce, use a fresh scratch directory. The index changes as NOAA publishes more days. Use a new snapshot and review any new candidates before updating the frozen result. Allow roughly 26 GB of downloads. This is a manual research task outside the scheduled dashboard refresh.

```sh
mkdir -p scratch
curl -fsSL https://noaaocm.blob.core.windows.net/ais/csv2/csv2026/index.html -o scratch/index.html
uv run --python 3.14 python scripts/ais_season.py scratch/index.html scratch/days > scratch/summary.json
```

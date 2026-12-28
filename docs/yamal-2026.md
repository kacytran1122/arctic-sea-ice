# 2026 Yamal berth replay

Freeze before matching. Retain every eastbound ship and departure month in web/public/yamal-east.json (Bellona, June–October). Exclude the Africa route and Arctic LNG 2. Report June separately outside the original July–November window.

Screen the TankerMap movement archive from commit 041a37d by normalized full vessel name and UTC departure month. List candidates and linked Asian calls for review only. No inference of destination, booking, discharge or delay from a name match, estimated arrival, port entry or missing observation.

Require independently checked IMO, exact Sabetta departure and same receiving terminal, original berth schedule published by departure and actual berthing in UTC as in scheduled-delay.md. Record both sources. Count pairs across all 37. For in-season pairs replay the frozen ice-impact.md day-seven signal at departure retrospectively. More than 48 hours late is positive. Report detected / late and false alarms / on-time, undefined for empty denominators. No variants. A hindcast cannot count as a saved live prediction. The historical 15/17 measures long trips, a different outcome.

## Evidence audit

Run `uv run python scripts/yamal_2026.py` with commit 041a37d available locally. Of 37 ship-months, 14 have one candidate departure, four have multiple, and 19 have none in this snapshot. No direct destination links in the monitored subset. No verified berth pairs found. A blank outcome means unknown, never on time. See [all rows](../web/data/yamal-audit.json) and [monthly sources](../web/public/yamal-east.json).

[Bellona](https://etc.bellona.org/2026/10/14/monthly-highlights-from-the-russian-arctic-august-2026/) identifies destinations for some ships. [Korea's free carrier schedule](https://www.data.go.kr/data/15151744/fileData.do) is incomplete and the version located was updated in 2025. [Kaohsiung actual entries](https://data.gov.tw/en/datasets/16826) cover 24 hours. [Port monitoring coverage](asia-watch.md) started after these voyages. No historical original booking and actual berth pair could be documented from these sources.

Only enter manually verified records in data/yamal-2026-evidence.json keyed by YYYY-MM and full ship name separated by a space. Include name, origin, day, imo, terminal and the scheduled-delay.md booking and arrival fields, with terminal also on both source records.

### One partial match in Jiangsu

[The city of Nantong](https://en.nantong.gov.cn/yangkouport/2026-10/13/c_1220123.htm) and [Jiangsu maritime authorities](https://js.msa.gov.cn/art/2026/10/13/art_278_1616798.html) report Georgiy Ushakov berthed at PetroChina Jiangsu LNG Terminal, Yangkou, on 9 October 2026 local time. The archive has a candidate departure on 25 September at 02:27 UTC (IMO 9750749), consistent with [Bellona's September list](https://etc.bellona.org/2026/11/04/monthly-highlights-from-the-russian-arctic-september-2026/). The notices lack an original schedule, exact berthing time and verified link to that specific Sabetta departure. Retain as a date-only lead outside the scored records.

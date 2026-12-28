# Does the satellite opening date help a shipper?

Registered 2026-12-28 UTC, before collecting 2027 outcomes. This is a new
operational question, separate from all four price tests. The historical CHNL
table format and published 2026 summary were inspected when designing it.
No historical summer counts toward this test.

## Decision and prediction

Would the project's usual opening date help a dispatcher plan the start of
the season for vessels without ice class? On June 1 UTC each year from 2027
through 2036, record the project's plain opening estimate (mean first open
day over the preceding 20 summers that opened within that window, rounded as
in opening_json). Use only records available at issue. Freeze it in the
weekly run log and a separate dated planning record in data/planning/.
Do not change forecasts/. A missing on-time record is missing evidence.
The reference prediction is August 19 every year, fixed today.

## Outcome and decision rule

Use the first CHNL annual transit list available by March 31 of the following
year covering at least through November 30. Archive its URL, retrieval date
and hash. Include only full transits explicitly labelled No Ice Class in either
direction with a valid NSR entry date June 1 through November 30. Use entry
dates as printed, not departure dates. Deduplicate by IMO and entry date.
The outcome is the first qualifying entry. Do not infer class or dates. An
absent list, unclear coverage, unresolved missing class or entry that could
change the first date, or no qualifying voyage makes that summer unscorable.
Report why. Do not substitute new summer years.

For each summer report the two absolute errors in days and their difference
(fixed minus rolling). A win requires strictly smaller rolling error. Ties
count as no win. Freeze the result on March 31, 2037. Require all ten
summers, at least nine wins and a mean gain of at least three days to call
this useful under the proposed planning threshold. Otherwise report
inconclusive for incomplete coverage or threshold not met for complete
coverage. Three days is an assumption, not a customer requirement.
No interim success claims, subgroup searches or retries.

This is a planning benchmark. Adjacent years can be dependent. Shipping
schedules, escorts, regulation and demand affect first entry. Even a win
cannot establish navigational safety, causation, price predictability or
commercial value. The first entry may predate a continuous open-water path.

Source format: [CHNL 2025 transit list](https://chnl.no/wp-content/uploads/2025/12/NSR-Transit-Voyages-2025-as-of-Nov-30-1.pdf).

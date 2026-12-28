# Does ice beat a seasonal forecast?

Registered before computing the comparison. We already know the 80% result
and monthly outcomes. This secondary analysis is exploratory. No model changes,
threshold searches or new markets. Freeze web/public/vessels.json at 8ce3ce6,
including both outcomes, both models, all four ice leads and all 15 calls.
Use the same monthly up versus flat/down definition and July–September
issue dates as [the vessel study](vessels.md).

## Primary comparison

Use 2020 as history. For each August, September and October in 2021–24,
predict up only if a strict majority of all earlier summers rose in that
same month. Ties predict flat/down. Use no current or later summer.
Compare hits for all methods on these same 12 targets. Report model minus
seasonal hits and paired wins/losses. This simulates historical availability
of prior-year outcomes, not publication of the later AIS reconstruction.

## Check for luck

Hold outcomes and seasonal predictions fixed. Permute five whole ice forecast
years including the warm-up year in all 120 orders, preserving calendar month
and cross-model dependence. Always score the last four slots. One-sided p
is the fraction with at least the observed excess hits over seasonality.
Use Holm across the 16 primary comparisons. Require positive excess and
adjusted p below .05. With five blocks, even the smallest possible first
adjusted p is 16/120. Interpret descriptively. Exchangeability of years
is an assumption. Changing coverage and regimes could break it.

## Context for the original 80%

Also show a descriptive comparison on all 15 calls. Hold out each year
and use the same strict majority rule on the other four summers.
This uses later observations and is not a live benchmark. No significance
test or selection between panels. Keep the archived study unchanged.

## Results

Run `uv run python scripts/seasonal_voyages.py` to rebuild the download.
The calendar got 9/12 Asia-share directions right. Original got 10/12 at
each lead, winning two disagreements and losing one. Ice trend got 9,
8, 9 and 7. In 24/120 calendar-preserving year orders the original model
did at least as well. Every adjusted p was 1. On departures the calendar
got 12/12, original 9/12 and trend 8, 7, 8 and 6. For the retrospective
15-call Asia check, calendar got 13 and original got 12. This does not
establish an advantage beyond seasonality or a trading return.

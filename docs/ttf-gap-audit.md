# Extended Dutch TTF replay

Frozen before scoring. We know the original result and have inspected the source tables. This is a separate sensitivity test, not independent validation. Preserve the [original test](dated-ttf.md), ledger and results. Use its same dates, features, expanding Ridge fits, shared training rows, decision rule and paired year sign test. Refit from 2012 including recovered training outcomes only once public. Report both totals, plus the newly covered subset descriptively. No tuning.

* Read the September Dutch spot row and its first monthly change (M−1) from each October GME issue, 2012–2025. September direction follows its sign if unambiguous. For August compare September with July multiplied by one plus that change. Allow half a unit of last-place rounding on both prices and the percentage. Require strict separation across the entire range or skip. Use these directions only as outcomes from the date of the October issue or later if July was published later. Never supply an August price as a feature. A September forecast still uses July TTF. The August result cannot train September or October forecasts.
* Use Rick Thoman’s dated October 1 and November 1, 2025 summaries of NSIDC mean Arctic extent for September and October. For June 2017 only, encode the May 3, 2017 NSIDC report's explicit April year-on-year tie as zero change at reported precision. This is an approximation, not an exact 2016 level. Leave June 2016 missing because the satellite outage prevented verification before May 31. Do not backdate the tie.
* Check all cutoffs, dates and the original replay. Dated publications can be corrected. No guarantee of immutable first releases. These are spot direction forecasts, not trading returns.

## Replay result

Run `uv run python scripts/dated_ttf.py --extended`. The original 106-month analysis stays separate. The extended replay scored 131 months. Calendar and gas got 70 correct, adding ice got 66. Ice fixed two calls and spoiled six (one-sided paired year p = 0.969). In the 25 restored months the counts were 13 and 12. Both got 11 of the 22 August and September calls right. The expanded training history can also change forecasts on previously covered dates.

[Supplement](../data/ttf-supplement.json) percentages are in chronological order by year. Find each October PDF and page under that year's September TTF entry in the [release ledger](../data/ttf-releases.json). The [forecast log](../web/data/extended-ttf.json) records publication dates and source links.

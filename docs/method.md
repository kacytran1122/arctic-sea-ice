# Method, fixed before any forecast model was fitted

Written 2026-12-27. The git history shows this file was added before the forecast code. Any later change goes in the list at the bottom, with its reason.

## What counts as open

A day is open when a ship could sail from the Kara Sea (68E) to the Bering Strait (66N) through water with less than 15% ice, on the 25 km satellite grid.

- Neighbouring cells must share a side, so the way through is about 25 km wide everywhere.
- The path stays south of 78N, except in Vilkitsky Strait (98E to 108E), where it may reach 78.5N. The strait straddles 78N, and a flat limit would cut it in half.
- One odd day inside a spell is smoothed out by a five-day majority vote.
- The season is the number of open days from June 1 to November 30.
- A day without satellite data counts as not open. The blank days are in July and August 1984 (a year the route was shut on every day we can see) and August 9 to 10, 2026 (two weeks before the route opened).

This measures open water seen by satellite. It is not advice on whether a ship may sail. Ice under 15% can still be dangerous, and ships with icebreakers sail when this measure says closed.

## The plain trend line

A straight line through the previous 20 seasons, extended one year, held between 0 and 183 days. Older years are left out because the route never opened before 1995, and a line through all those zeros describes nothing.

## The ridge forecast

It predicts how far the trend line will miss, then adds that to the trend line. With no useful signal it returns the trend line itself, so any gain has to come from the ice maps.

Five inputs, each measured as its distance from its own 20-year trend line:

1. Kara Sea ice cover
2. Laptev Sea ice cover
3. East Siberian Sea ice cover
4. Chukchi Sea ice cover
5. Ice cover in the Laptev and East Siberian seas the September before

Inputs 1 to 4 are 10-day averages that end 8 days before the forecast date (May 15 to 24 for June 1, June 14 to 23 for July 1), so that the final version of the data is always out in time.

- Model: scikit-learn `RidgeCV`, inputs scaled but not centred, no intercept.
- Penalty: picked from `numpy.logspace(-1, 4, 11)` by leave-one-out, using only years before the one being forecast.
- Training years: 1995 to the year before the forecast. Before 1995 there is nothing to learn from, because both the line and the season are zero.

## The test

Forecast each year from 2007 to 2026 using only earlier years. Compare the average miss, in days, with the trend line's average miss. Years 1999 to 2026 are a second look, reported but not used to decide.

The gain gets a 90% range by redrawing the 20 years 10,000 times. **Rule: if that range includes zero, the published number is the trend line, and the page says the ice maps added nothing we can measure.** June 1 and July 1 are judged separately. With 20 years, a gain under about 5 days cannot be told from luck.

## The contract

It pays $10,000 for each day the season falls short of 60, so at most $600,000. Prices are average payouts, with no profit margin and no interest.

- **Last 20 years:** the average payout over 2007 to 2026, as if nothing were changing.
- **With warming:** next year's trend line value, plus each of the 20 misses the trend line made in the test, averaged. Using real misses keeps the size of past surprises.
- **With the forecast:** the same, using the published forecast and its own misses.

Ranges come from redrawing the 20 years 10,000 times (5th to 95th percentile).

## Scoring

Forecasts are saved on June 1 and July 1 and never edited. If a run is missed, the forecast can still be saved until July 31, using only the ice data it would have had on time, and the page marks it late. If the satellite missed half or more of the days an input needs, the forecast is the trend line. A provisional score appears from November 15. The final score comes once November 30 is in the final data, in the first week or so of December.

## What had been seen before this was written

Season lengths under several definitions of "open", the miss of a trend line fitted to all years since 1979 (17 to 21 days, depending on the definition), and rough price arithmetic. No ridge model had been fitted, and no input had been compared with a season. The definition was kept for its meaning, even though it does not reproduce the numbers in the original project brief.

## Changes since

- 2026-12-27, before any result was used: for seasons after 2027, the 20 test years move along with the season being forecast (2008 to 2027 for 2028, and so on).
- 2026-12-27, after the first result: added a luck check (`scripts/luck_check.py`). It shuffles the ice inputs between years and counts how often shuffled data beats the trend line by as much as the real data. It is shown on the page but does not decide anything.
- 2026-12-27, after an independent review: added the late-saving and missing-data rules under Scoring. They change no past result.

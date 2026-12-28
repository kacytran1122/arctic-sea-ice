# Daily open-water outlook • registered 2026-12-28 UTC

A separate, prospective experiment. Never modify the seasonal records, test
definitions or price study. The target is the raw daily satellite path under
the existing 15% rule, before the seasonal five-day filter. This is a
satellite indicator, not permission to sail. No weather or AIS input.

Issue once per UTC calendar day on the first successful run. Use the latest
available observation strictly before today, no more than five days old.
Skip missing states or stale inputs. Never backfill or revise issues. Save
the UTC timestamp, input date, observed state and probabilities. Targets are
1, 3, 7 and 14 calendar days after issue, including across year boundaries.

For each target date take the same month and day in each of the 20 years
preceding the issue year (February 29 becomes February 28 in non-leap
years), plus or minus seven days. Only use pairs strictly before the issue
year with final observed data at both ends. Pair each historical target with
a day the same number of days earlier as the gap from input to target.
Use pairs starting in the current observed state. With fewer than 20 matched
pairs, use all eligible pairs. With fewer than 20 total, withhold the issue.
Estimate open probability as (open outcomes + 1) / (pairs + 2).
Compare to persistence (repeat latest observed state, probability 0 or 1).

Score against the first available final satellite state for each target.
Missing or preliminary observations remain unscored. Freeze each score once.
Report mean squared probability error (Brier, lower is better) per horizon
and the identical-target persistence score. Daily, weekly and monthly
descriptions group by UTC observation date. Weeks start Monday. Report
partial periods and sample size. The first full review covers targets in
2027 after final data arrive, reporting both all-year and June–November
errors separately for all four horizons. No horizon selection, significance
claims or tuning from these results. Overlapping days are dependent and
winter closures can make trivial predictions look strong.

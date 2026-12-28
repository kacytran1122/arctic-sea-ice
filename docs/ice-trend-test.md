# Detecting open days with recent ice changes

Registered 2026-12-28 UTC before fitting or scoring this challenger. The
existing model's 2006–2025 results were already visible. This is a paired
historical comparison, not independent confirmation. No variant search.

## Frozen design

Use the same data, daily unsmoothed path, dates, lags and target-year groups
as [the original replay](daily-backtest.md). Use data/daily.csv at 8703333.
Compare with the published current model counts in web/public/daily-backtest.json
at 5b9f7fb. Verify full coverage and matching actual open counts by target year,
season and lead. Stop on any mismatch. Include every 1, 3, 7 and 14 day target.

Fit once per UTC issue year and lead. Train on final observed targets in the
preceding 20 calendar years through January 1 of the issue year minus eight
days, inclusive. The input date is target minus lead minus two days.
Use complete final maps as proxies for the observations available then.
Features in order:

1. Target day of year, input year, input open flag.
2. Open fraction over trailing 3, 7 and 14 days including input.
3. In order Kara, Laptev, East Siberian and Chukchi, each sea's current
   concentration and its change since 3, 7 and 14 days earlier.

Skip incomplete training examples. If a replay feature is missing, use
the current model's probability for that date. Fit scikit-learn
ExtraTreesClassifier with 128 trees, min_samples_leaf=5, max_features=0.8,
random_state=20261228, no class weighting, otherwise defaults. Blend
75% tree probability with 25% of the observed 0/1 state to preserve short-term
continuity. Keep the existing 50% cutoff. No changes to the live forecasts.

## Decision and reporting

Primary comparison is the share of actual open days detected June–November.
Call a lead improved in the replay only if it detects more, has no higher
Brier error and has no lower classification accuracy, all on those same dates.
Show false opens, missed days, precision, accuracy and Brier for both models.
Also report all months. Show annual counts and pool by summing counts before
division. Count each day once per lead. No ranking by a selected subset.

For sensitivity to individual seasons, resample paired target years with
replacement 20,000 times (NumPy default_rng seed 20261228, common draws across
leads), recompute pooled recall differences, report 2.5th and 97.5th
percentiles, omitting samples without open days. These descriptive ranges
do not correct for multiple leads or dependence across years. Do not claim
significance or deploy a replacement based on this test. Check prospectively
before operational use. No forecasts in either existing archive may change.

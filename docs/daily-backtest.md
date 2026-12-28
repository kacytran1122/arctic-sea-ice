# Historical daily replay, registered 2026-12-28 UTC

This protocol precedes the first replay. Freeze inputs at repository revision
8703333cb70a1206298c09e1c2ade4c7b32b5983 (data/daily.csv). Use the last 20
complete calendar years, January 1, 2006 through December 31, 2025 by UTC
target date, including leap days. Report all targets and June through November
targets separately. Group by target year for inspection. Never write replay
results to either live archive.

For each lead (1, 3, 7, 14 days), issue on target minus lead. Simulate a
two-day reporting lag, as observed for the first live issue. Use the exact
issue-minus-two-day archived state as input. Only complete, final satellite
rows qualify. Use the unchanged outlook.estimate function and its prior 20
years of pairs, admitting historical final rows through issue minus eight
days to allow for finalization. Withhold if the input or final outcome is
unavailable or fewer than 20 eligible pairs exist. Retain the raw 15% daily
path. Neither the smoothed seasonal outcome nor prices enter the test.

Primary metric is the mean squared probability error (Brier score) versus
repeating the input state as 0 or 1 on the same targets. Report scored and
eligible calendar counts. For interpretation, classify probabilities of at
least 50% as open. Report model and repeat-state accuracy, actual open days,
share of open days correctly detected, false opens, and always-closed accuracy.
Pool days with equal weight. No tuning, retries of variants, significance
claims or selection among horizons. A lower Brier score can coexist with
fewer correct classifications.

Archived maps may differ from the preliminary ones originally available.
Release timestamps and original versions are unavailable. This reconstruction
uses simulated availability and cannot establish live performance. Many
nearby dates share a single ice event, and winter closures inflate accuracy.

# GasPulse · all five signals

Frozen before fitting this joint model. The individual tests are known. This is a follow-up on the same period and not an independent validation.

Follow [the five-signal protocol](gaspulse.md) with one change. Enter all five fixed features together in one expanding Ridge fit, alongside the identical calendar terms. Use rows with all five readings at the origin. No imputation, interaction terms, feature selection, alternative weights or tuning. Standardize each feature separately on settled training rows only. Alpha 1, unpenalized intercept. Retrain the calendar-only model on exactly those rows. Exclude missing origins without removing price sessions from the horizon clock.

Start April 2024, first eligible evaluation July 1 2025, through the December 28 2026 close. At least 160 settled labels per horizon. Score strict rises vs flat/down after 1, 3, 7 or 14 observed trading sessions. Report both accuracies, paired hit difference and count by horizon. Treat results as descriptive given overlapping forecasts, input revisions, slow pipeline releases and multiple comparisons.

Use the same live lock, cutoff and settlement rules. A combined call can be appended to the current open issue window with its own timestamp only if all five features are available. No retroactive live calls, replacement or pooling.

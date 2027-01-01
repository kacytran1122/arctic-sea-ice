# Did the reversal work before 2022?

Registered before scoring. Freeze the [50% to below 55% reversal](gaspulse-reverse.md). Use the free Yahoo Finance NYMEX TTF=F daily EUR series only. The pull from 2000 through 2021 begins on 23 October 2017. All 1,056 closes match the pre-2022 prefix already used for training. They were outside the original reversal scoring dates, but the price model trained on them and the 2022 test used 2021 for confidence. This is a historical transfer check, not an independent holdout. Historical revisions and dated contract availability cannot be recreated.

Use 2017–18 for the expanding price fit and the full 2019 calendar year to initialize confidence, just as 2021 initialized the original study. Generate the same 21-session return forecasts with calendar controls, using only outcomes known by the origin. Use the same volatility and trend groups, last 126 settled comparable calls, adjustment toward 50% and unrounded band. Keep every call outside the band. Score all 2020–21 origins whose seventh subsequent close falls before 2022. Report both years by origin, all rolling windows of 252 dates, hits, reversals, and windows strictly above 57.2%. Compare against the unchanged model on identical dates, the earlier 59.9% result and the 57.2% reference from a different sample.

Use the existing paired circular block bootstrap, 10,000 draws of 21-date blocks, seed 20261229. Report 95% accuracy and gain intervals. Require both lower bounds to exceed 57.2% and zero respectively to claim convincing support. No parameter search or extra samples after scoring. Live forecasts stay separate.

## Results

| Origins | Original | Reversal | Changed | Right after reversal |
| --- | ---: | ---: | ---: | ---: |
| 2020 | 161/253 | 144/253 | 49 | 16 |
| 2021 | 146/245 | 139/245 | 13 | 3 |
| Both | 307/498 (61.6%) | 283/498 (56.8%) | 62 | 19 |

The reversal lost 24 correct forecasts. It beat 57.2% in zero of 247 windows. The original beat 57.2% in 166. The windows overlap heavily. The 95% block range was 46.2% to 67.7% for reversal accuracy and −13.7 to +2.4 percentage points for its change from the original. Neither criterion passed. These results do not establish a reliable advantage or prove the earlier gain came from chance.

[Yahoo Finance history](https://finance.yahoo.com/quote/TTF%3DF/history/) · [Daily query](https://query1.finance.yahoo.com/v8/finance/chart/TTF=F?period1=946684800&period2=1640995200&interval=1d) · [Archived decisions and input digest](../data/gaspulse/early_reverse.json)

Run `uv run pytest tests/test_early_reverse.py` offline. To reproduce the fit from a saved Yahoo response, use `early_reverse.evaluate(study.daily["prices"](raw, early_reverse.CUTOFF))` with the response bytes. The 2019 confidence history uses only settled outcomes on each date. The final seven 2021 origins have no pre-2022 settlement and are excluded. No live forecast or benchmark was changed.

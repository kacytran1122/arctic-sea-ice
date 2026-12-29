# Does reversing 50–55% calls help?

Registered before replay. We picked the band after seeing 132 right out of 305 on the same history. Treat the replay as exploratory. No threshold search or retuning.

Keep the [daily model](gaspulse-matched.md) on every date. Reverse higher and unchanged-or-lower only when the original unrounded confidence is at least 50% and below 55%, matching the [earlier replay](gaspulse-daily-replay.md). Keep the original direction elsewhere. Compare both rules to the seventh subsequent close on all 1,246 dates and 995 rolling windows of 252 dates. Report hits overall and in the band, windows strictly above 57.2%, windows beating the original, ties and the latest window. The benchmark comes from another sample. Use paired 21-origin circular block resampling with 10,000 draws and seed 20261229 for 95% ranges on accuracy and gain. These ranges do not account for choosing the band after seeing the data. Adjacent windows share 251 dates. Historical prices cannot reproduce all live contract checks.

Track a separate timestamped live decision for each newly issued daily call or today's still-open call within its original issue window, with zero subsequent closes and an unchanged reference. Never overwrite a forecast or fill earlier dates. Use the same matched settlement and suspension status as the original. Compare only paired results, keeping the original as primary. Original confidence describes the original direction.

## Results

| Sample | Original | Reversal |
| --- | ---: | ---: |
| All dates | 705/1,246 (56.6%) | 746/1,246 (59.9%) |
| Changed calls | 132/305 (43.3%) | 173/305 (56.7%) |
| Windows above 57.2% | 407/995 | 695/995 |
| Latest window | 152/252 (60.3%) | 172/252 (68.3%) |

The new rule gained 41 hits, or 3.3 percentage points. It beat the original in 836 windows, tied in 4 and lost in 155. The 95% block range was 54.3–65.5% for accuracy and −1.5 to +8.3 percentage points for the gain. Zero remains plausible. Only 11 historical calls had both dated checks available. We need new, paired live results to test whether the gain holds.

Run `uv run python -m gaspulse.reverse` to reproduce the chart and `uv run pytest tests/test_reverse.py` to cross-check every window. The live log stores the test by reference date under `reverse`. Both columns use the result under `matched`.

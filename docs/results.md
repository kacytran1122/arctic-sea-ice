# Results, and how they differ from the first project notes

Run on 2026-12-27 with ice data through 2026-12-26.

| First notes | Measured here | Why it differs |
|---|---|---|
| A trend line misses by about 22 days | 23.0 days, 2007 to 2026 | Close. The exact figure depends on the test years |
| Worth about $86,000 on the last 20 years | $181,000 | What counts as open, see below |
| About $7,000 with warming | $103,000, range $49,000 to $161,000 | Same reason. Also, seasons have grown little since 2008 |
| Suez averaged 19,800 ships a year, 2019 to 2024 | About 20,300 | 121,902 ships over six years |
| 175 ships crossed the full route in 2026 | 175 crossings by 126 ships | Some ships crossed more than once |

## Why the prices differ

The first notes do not say what "open" meant. Several rules were tried before the method was fixed. Average shortfall below 60 days, over the last 20 years:

| Rule | Shortfall | At $10,000 a day |
|---|---|---|
| A connected path with less than 15% ice (used here) | 18.1 days | $181,000 |
| 80% of a fixed lane has less than 15% ice | 18.8 days | $188,000 |
| 80% of a fixed lane has less than 50% ice | 7.3 days | $73,000 |
| Average ice along the lane is below 20% | 5.2 days | $52,000 |

The looser rules land much closer to $86,000, but they count days when no ship could get through. The strict rule was kept because it is what "open" means. The exact lane matters too: another way of drawing it gave 8.2 days for the third rule.

## Forecast test

| | June 1 | July 1 |
|---|---|---|
| Trend line's average miss | 23.0 days | 23.0 days |
| Ridge forecast's average miss | 21.8 days | 21.3 days |
| Gain | 1.3 days | 1.7 days |
| 90% range of the gain | 0.4 to 2.2 | 0.2 to 3.3 |
| Gain from 2007 to 2020 | 0.0 | -0.2 |
| Gain from 2021 to 2026 | 4.2 | 6.2 |
| Shuffled ice data does as well | 5.4% of the time | 2.6% of the time |

By the rule set in advance, the range leaves out zero, so the ridge forecast is the published number. The gain is still small, and it comes from one stretch of years. If neighbouring years are redrawn together in blocks of four, the July range just touches zero (-0.1 to 3.9).

Second look, 1999 to 2026: the trend line misses by 19.6 days, the June 1 forecast by 18.7 (gain 0.9, range 0.3 to 1.6) and the July 1 forecast by 18.4 (gain 1.2, range 0.1 to 2.4).

`scripts/results_check.py` prints the second look, the block ranges and the other rules. `scripts/luck_check.py` does the shuffling.

## Checks on the definition

- 2007 counts as closed all summer. The September map shows ice filling Vilkitsky Strait.
- 2020 is the longest season, 105 days.
- For 2026 the Centre for High North Logistics describes open water for about 40 days, from early September to about October 10. This measure gives 51 days, August 25 to October 14, so it is a little generous.
- At first a flat 78N limit cut Vilkitsky Strait to half its width. Fixing that, before any model was run, moved three seasons by 1 to 3 days.

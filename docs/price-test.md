# Do freight or gas prices follow the Arctic season?

Written 2026-12-27, before any price was compared with the ice. The git history shows the first draft and this final version, both added before the test code. An independent review of the draft led to most of the changes between them.

## The question

On June 1 and July 1 we save a forecast of the Arctic season. Does it also tell you where shipping and gas prices go that summer?

That can only work if prices move with the season itself. So the real season is tested first, as if the forecast had been perfect. The forecast is tested only for prices that pass.

## Four tests

Directions are fixed in advance, from how the route could matter.

| Price | A longer season should | Summers |
|---|---|---|
| Gas in Europe | raise it, because Yamal LNG goes to Asia instead | 2018 to 2026 (9) |
| Gas in Asia compared with Europe | lower it, for the same reason | 2018 to 2026 (9) |
| Bulk freight | lower it, because shorter voyages free up ships | 2010 to 2026 (17) |
| Deep sea freight | lower it, for the same reason | 2010 to 2026 (17) |

Yamal LNG first shipped in December 2017, and full crossings began in 2010. Earlier summers cannot carry an effect.

- **Prices:** monthly, from FRED. Gas in Europe `PNGASEUUSDM` and Japan `PNGASJPUSDM` (IMF), bulk freight `IGREA` (Dallas Fed, built from dry bulk shipping rates, in percent from its own trend), deep sea freight `PCU483111483111` (US producer prices).
- **Price change:** the August to October average minus May, on a log scale. IGREA is already in percent, so its change is a plain difference.
- **Season signal:** open days minus the trend line for that year, as in `docs/method.md`.
- **Link:** Spearman rank correlation, signed so that positive means the expected direction.

## The rule

A link is found only if all three hold:

1. The chance of luck is under 5%. That is the share of 100,000 shuffles with a link at least as strong, one-sided, Holm-corrected across the four prices.
2. It stays under 10%, uncorrected, with any one summer left out.
3. The same test on the previous summer's price change does not pass at 5%.

Only then are the forecasts tested for that price: June 1 against the change from May, July 1 against the change from June, Holm-corrected across the two, with the forecast signal rounded to whole days. "Predicts" is kept for forecasts saved from 2027 on. Otherwise the page says no link was found.

## What the test can and cannot see

After the correction, 9 summers need a rank link of about 0.73 and 17 summers about 0.55 (worked out exactly afterwards: 0.77 and 0.55). To turn that into prices, an effect of known size is added to the real price changes, using shuffled seasons, and the first two parts of the rule are run on it. The page reports the smallest effect caught 80% of the time.

## Reported, but not deciding anything

- Gas in Asia on its own, because it moves with gas in Europe.
- Gas in the United States (`PNGASUSUSDM`), which should show no link.
- The June 1 and July 1 forecasts against each price.

Monthly ice data is not used to get more points. The route opens and closes once a summer, so months would add rows without adding information.

## Opening date

Shippers need a date as well as a length. The plain estimate is the average opening date over the previous 20 summers, leaving out summers that never opened.

Reading the date off the forecast season length was tried first, during the review. It missed by 11 to 12 days and the plain average by about 11, so it was dropped.

One more attempt is fixed here before it is run: the same ridge regression, with the same five inputs, predicting how far the average date will miss. It trains on opened summers from 1995 on (in practice from 1999, the first with an earlier opening to average) and is tested on 2008 to 2026. As with the season length, it is used only if the 90% range of its gain leaves out zero.

**Result of that attempt:** it did worse than the plain average on both dates (13.4 and 11.9 days against 11.3).

One last attempt, written down before it is run: a forecast on August 1, about three weeks before a typical opening. Same five inputs and same model, with the ice measured from July 15 to 24. Summers that had opened by July 24 are left out, because there is nothing left to forecast. Same rule for using it. If it fails, the page gives the plain average and says so.

**Result:** also worse, 11.1 days against 9.6 for the average. The page gives the plain average.

## Ships

Full crossings per year, 2010 to 2026, are read off a chart by the Centre for High North Logistics (`data/voyages.csv`). They had been seen next to the season lengths before this was written, so that comparison is a description and not a test. The 2013 count includes 31 voyages that did not cross both ends of the route.

# Results

Run on 2026-12-27, once, under the rules above. Prices downloaded the same day.

| Price | Summers | Link with the real season | Needed | Chance of luck, corrected | Link found |
|---|---|---|---|---|---|
| Gas in Europe | 9 | -0.28 | 0.77 | 100% | No |
| Gas in Asia compared with Europe | 9 | 0.20 | 0.77 | 91% | No |
| Bulk freight | 17 | -0.24 | 0.55 | 100% | No |
| Deep sea freight (US) | 17 | 0.56 | 0.55 | 4.3% | Yes, barely |

**The forecasts called none of them.** Only deep sea freight reached the second stage. There the June 1 forecast has a link of 0.27 and the July 1 forecast 0.31, and luck does as well 23% of the time after the correction.

Reported only: gas in Asia on its own -0.33, gas in the United States -0.10. Neither is a link.

## How far to trust the freight result

It passes all three parts of the rule (the worst chance with one summer left out is 3.4%, and the summer before shows nothing, 28%). Deep sea freight was about 0.9% lower for every 10 extra open days. These checks were run afterwards, with `scripts/price_checks.py`:

- It leans on a few summers. Before any correction, the chance of luck is 1.1% with all of them, 3.7% without 2020 to 2021, 4.8% without 2021 to 2024 and 7.4% without 2021 to 2022. None of the last three would survive the correction for four tests.
- It is weaker in halves (7.5% for the first 8 summers, 12.7% for the last 9) and when the change is measured from July instead of May (6.7%).
- Freight did not follow the number of ships on the route (link 0.06). In 2026 crossings jumped to 175 and freight rose 18.5%.
- Those 175 crossings carried 6.3 million tons, about 0.05% of the 12.3 billion tons moved by sea in 2025. That is too little to move a US price index.
- From 1995 to 2009, before ships used the route, the link ran the other way (-0.43).
- The size, 0.9%, is under the 2% this test can reliably catch. Results that just pass in a small sample tend to be overstated.

So it is a pattern in hindsight, not a cause and not a forecast. New summers will show whether it lasts.

## What the test would miss

Smallest effect caught 80% of the time, for 10 extra open days: gas in Europe about 25%, gas in Asia compared with Europe about 7%, bulk freight about 14 points, deep sea freight about 2%. A season usually lands about 24 days from its trend line, so for gas in Europe a typical season would have to move the price by about 70% to be caught. This test rules out only very large effects, above all for gas.

## Earlier work

A search found no study that tests past freight or gas prices against Arctic ice. The nearest title is Zhang and others, [Limited increases in Arctic offshore oil and gas production with climate change and the implications for energy markets](https://doi.org/10.1038/s41598-024-54007-x) (2024). Its text could not be opened here, so what it says about prices is unchecked. A 2021 conference talk on pricing Arctic route access, mentioned in the project brief, did not turn up either.

## Running it again

Each December, once October prices are out: `uv run python scripts/price_test.py`, then read the page text before publishing, because the result may change.

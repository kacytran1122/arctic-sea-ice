# Does the ice forecast predict freight or gas prices?

Draft written 2026-12-27, before any price was compared with the ice.

## The question

On June 1 and July 1 we save a forecast of the Arctic season. Does it also tell you where shipping and gas prices go that summer?

## Prices

Monthly, free, no sign-in, from the St. Louis Fed (FRED).

| Price | Series | Why it could react |
|---|---|---|
| Gas in Europe | PNGASEUUSDM (IMF) | An open route lets Yamal LNG go to Asia instead of Europe |
| Gas in Asia | PNGASJPUSDM (IMF, Japan) | More Arctic LNG arrives in summer |
| Gap between the two | log(Asia / Europe) | The most direct effect of the route |
| Bulk freight | IGREA (Dallas Fed, built from the Baltic Dry Index) | Shorter voyages free up ships |
| Deep sea freight | PCU483111483111 (US producer prices) | Same, on contract rates |

## What is compared

- Change in price: log of the August to October average over the month before the forecast (May for June 1, June for July 1). IGREA is already in percent, so its change is a plain difference.
- Ice signal: the ice forecast minus the trend line, which is the part the ice maps add.
- Best possible signal: the real season minus the trend line, as if the forecast had been perfect. If this does not line up with prices, no better ice model can help.
- Check on the test itself: the change in the oil price (Brent, POILBREUSDM) over the same months. Oil is known to move gas prices, so the test should find that link.
- Years: 2007 to 2026, the same 20 as the forecast test.

## The test

- Link strength: Spearman rank correlation, so that 2008 and 2022 do not decide everything.
- Luck: shuffle the years 100,000 times and count how often the link is at least as strong. Holm correction across the five prices.
- Prediction: for each year from 2012, fit a line on earlier years only, and compare its miss with "the price does not change".
- Rule: we say the ice predicts a price only if the corrected chance of luck is under 5% and the prediction beats "no change".
- We also say how strong a link would have to be for 20 years to show it.

## Opening date

The forecast now also gives a date. It is read off a straight line through earlier years, from season length to first open day. Tested on 2008 to 2026, one year ahead, against the average opening date of earlier years. 2007 never opened, so it has no date to score.

## Ships

Full crossings per year come from the Centre for High North Logistics, 2010 to 2026. These had been seen next to the season lengths before this was written, so that comparison is a description, not a test.

# Arctic sea ice

Predicts how many days the sea route north of Russia will be open each summer, then prices a contract that pays $10,000 for each day the season falls short of 60.

## Results on December 27, 2026

| | |
|---|---|
| Open days in 2026 | 51 (August 25 to October 14) |
| Trend line for 2027 | 62 days |
| Average miss of the trend line, 2007 to 2026 | 23.0 days |
| Average miss of the June 1 forecast | 21.8 days |
| Average miss of the July 1 forecast | 21.3 days |
| Contract price going by the last 20 years | $181,000 |
| Contract price counting the warming trend | $103,000 (90% range $49,000 to $161,000) |

The forecast beats the trend line, but only just, and all of the gain comes from 2021 on. The first forecasts made in advance are due on June 1 and July 1, 2027. They are the real test.

## How it works

1. **Ice maps.** Daily satellite maps from NSIDC, free and without a sign-in. A day counts as open when water with less than 15% ice links the Kara Sea to the Bering Strait.
2. **Forecast.** A straight line through the last 20 seasons, plus a ridge regression that estimates how far that line will miss, from ice cover in late spring and the September before.
3. **Price.** The average payout over the misses the forecast made in the past.
4. **Weekly update.** GitHub Actions adds new days every Monday and saves the forecasts on June 1 and July 1. A saved forecast is never overwritten.
5. **Page.** Vite, TypeScript and Observable Plot, served as static files by Cloudflare.

The rules were written down before any model was run: [docs/method.md](docs/method.md). How the results compare with the first project notes: [docs/results.md](docs/results.md).

## Run it

Needs [uv](https://docs.astral.sh/uv/) and Node 22.

```sh
uv run seaice weekly              # new ice data, any forecast that is due, page data
npm --prefix web ci
npm --prefix web run dev          # open the page

uv run pytest                     # tests
npm --prefix web test
uv run python scripts/results_check.py   # extra figures in docs/results.md
```

`uv run seaice build` remakes the whole table from 1978. It downloads about 4 GB, and is only needed if the definition of an open day changes.

## Where things are

| Path | What it holds |
|---|---|
| `data/daily.csv` | One row per day since October 1978: open or not, and ice cover in four seas |
| `data/maps.json` | Ice maps for every September 15, plus the latest day |
| `forecasts/` | Saved forecasts, one file each |
| `src/seaice/` | Download, route finding, forecast, price |
| `web/` | The page |

## Limits

This is a study, not sailing advice, and nobody is selling the contract. Satellite squares are 25 km wide and cannot see scattered ice that could still damage a ship.

## Data

Meier, W. N., Fetterer, F., Windnagel, A. K., Stewart, J. S. and Stafford, T. (2026). NOAA/NSIDC Climate Data Record of Passive Microwave Sea Ice Concentration, [version 6](https://doi.org/10.7265/b18j-z797), and the [near-real-time version 4](https://doi.org/10.7265/tm2n-1m33).

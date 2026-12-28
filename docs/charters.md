# Seven-summer LNG charter replay

Registered before scoring the extension. The 2024–25 scores, older market
studies and the chart directions were already visible. This is exploratory,
not independent validation. Keep the original six-month study intact.

Use the archived monthly-signal.json from 5eafc5a. Evaluate original and
ice trend separately at 1, 3, 7 and 14 days. Use July 31, August 31 and
September 30 issues each year from 2019 through 2025, in order. Predict
whether next month's global monthly average steam turbine LNG spot
charter rate rises versus the preceding month. As in the prior study,
above-normal route opening probability calls flat/down, below or equal
calls up. Count flat as not up. No other variants or markets.

For 2019–23 take the sign of successive plotted July–October heights in
[GECF November 2023, printed page 44, figure 94](https://www.gecf.org/Portals/0/xBlog/uploads/2025/5/14/mgmr-november-2023.pdf#page=52).
Use the original PDF vector line vertices, increasing y means up.
Plot precision may affect close months. For 2024–25 use the existing
[GECF monthly directions](lng.md) without changes. Stop on missing data.

Show hits out of 21, annual hits and both constant guesses. Compare with
the better constant guess in hindsight. For each of eight comparisons,
enumerate all 5040 year shuffles preserving monthly order within summers.
Report the share scoring at least as well and Holm-adjusted p across eight.
Require strictly beating the benchmark and adjusted p below .05 for a
statistical flag. Changing market regimes limit exchangeability. These
are global rates, not Arctic vessel quotes. No profits or costs tested.

## Reproduction and results

Run `uv run python scripts/charters.py` to generate web/public/charters.json.
The heights in the script are PDF points, not dollar estimates. To check
them, inspect Figure 94 on PDF page 52. Follow the five legend lines
in year order at x coordinates approximately 208, 225, 241 and 258 points.
The slight fall in August 2021 is just 0.24 points on this chart.
The 2023 directions also agree with the September, October and November
2023 reports. The later six directions come from web/public/lng.json.
In the download, true means a rise and calls follow the same month order.

Always predicting a rise scored 12 of 21 and always flat/down scored 9.
The original model scored 11 at every lead. Ice trend scored 10, 11, 9
and 10 respectively. No comparison passed. The additional history is
for charter rates only. The shorter Sabetta voyage and destination
series remain separate.

# Market regime selection for Dutch TTF

Registered before evaluating this selector. The two component histories are known. The retrospective result is exploratory. No tuning, alternative thresholds, backfilling or model promotion.

**Decision.** Choose between the existing 21-session return model (the strongest price benchmark) and the four-indicator fundamentals model for the next seven observed TTF trading sessions. Use strict price increases versus unchanged or lower. Require both forecasts.

**State.** At each forecast close classify the trailing 21-session log return as positive or nonpositive. Classify the population standard deviation of those 21 daily log changes as elevated if strictly above the median of the preceding 252 rolling volatilities, excluding today's reading. Otherwise classify it as normal. Use completed TTF=F closes only. These two binary characteristics form four regimes.

**Learning.** Start with no comparative history. Within the current regime consider the most recent 60 settled disagreements between the two models, including outcomes settled at today's close. Choose fundamentals when at least 12 disagreements have settled and fundamentals has at least three more correct forecasts than price in that window. Use price otherwise. No update from agreement or pending outcomes. Record the preferred model even when both agree.

**Evaluation.** Replay the same 1,046 matched origins from 2022 through 2026 as the [fundamentals study](gaspulse-fundamentals.md). Check settlement dates and directions against TTF and the archived benchmark. Report overall, yearly and per-regime accuracy, changed decisions, errors corrected and introduced. Require accuracy strictly above 57.2% and a paired 95% lower bound above zero against the matched price benchmark. Use the [existing block procedure](gaspulse-five-years.md) with blocks of 21 forecasts, 10,000 replicates and seed 20261229. Subgroups are descriptive. Fixed historical data may include revisions or estimated arrivals.

**Forward test.** Seed learning with these historical decisions. Add only actual settled forward disagreements using their original recorded regimes. Use the existing issue, reference-price and settlement checks. Store timestamp, regime, training counts, component forecasts and selected direction once per eligible close. Show live accuracy separately from the replay.

## Results

The selector achieved 560/1,046 (53.5%) versus 597/1,046 (57.1%) for price and 551/1,046 (52.7%) for fundamentals. The paired difference against price was −3.5 percentage points (95% interval −8.6 to +1.2). It fell short in each of the four regimes. It selected fundamentals 440 times, changing direction on 205 dates and correcting 84 errors while introducing 121.

The [decision log](../data/gaspulse/regime.json) and [summary](../web/data/regime.json) document the comparison. Run `uv run pytest tests/test_regime.py` to verify the decisions and live safeguards. To rerun from a Yahoo TTF=F daily chart response including at least 274 closes before 2022 and ending December 28 2026, use the following command.

```sh
uv run python -c 'from pathlib import Path; from gaspulse import regime, study; print(regime.evaluate(study.daily["prices"](Path("chart.json").read_bytes(),study.END+study.DAY))[1])'
```

The December 28 reference close changed after earlier models were issued. The scheduled process displays the observed regime and withholds the selector forecast on a mismatched reference. No prior forecast was replaced.

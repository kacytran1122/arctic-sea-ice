# Seven-session signal agent v1

Frozen before evaluating the new signals. The five-year result and 568/1,051 flat-or-down benchmark are known. This is exploratory. Live forecasts are a separate forward test. No automatic model promotion, trading, new sources or rule changes.

1. Collect completed daily Dutch TTF=F closes from [Yahoo Finance](https://finance.yahoo.com/quote/TTF%3DF/history/) starting October 2017.
2. Validate the contract, ordered dates and positive prices. Use the seven subsequent observed sessions, strict rise versus flat/down. Skip issuing on stale feeds or outside the existing lock window.
3. Generate six price signals from log closes. At 5 and 21 sessions each, calculate the return, population standard deviation of daily returns, and distance from the trailing mean log close (including today, window length equal to the horizon). No window search. Fit a separate calendar plus one signal Ridge expert for each, using the existing expanding settled-only fit and 160-row minimum. Include an always-flat/down expert.
4. Starting in 2021 record expert calls. At each origin select the expert with most correct calls among the last 126 settled origins, including settlements today. Require 126. Break ties in favor of flat/down, then in the order return, volatility, distance with shorter window first per family. Reconsider every close. Lock all calls and the selected action. After launch use saved live expert calls for feedback, without backfilling missed live calls.
5. Score the adaptive policy as the sole primary test on exactly the 1,051 previously published origins in 2022–26. Verify dates and realized directions against the saved seven-session log. Compare with always flat/down on those dates. Use the [same block procedure](gaspulse-five-years.md). Require the 95% lower bound for paired gain above zero and accuracy above 54% to flag a candidate. Show all expert scores as diagnostics only. Live evaluation uses all eligible new calls, reporting the realized flat/down rate alongside the original 54% hurdle.
6. Publish scores and provenance separately. For live feedback use the last 126 settled historical expert rows through Dec 28 2026 until displaced by new settled calls. Keep the original five-signal forecasts untouched. This bounded online agent chooses between existing actions. It has no LLM, external browsing, execution or spending authority.

## Results

On the matched dates, the policy scored 555/1,051 (52.8%) against 568/1,051 (54.0%). The difference was −1.2 percentage points with a paired 95% interval of −7.7 to +5.6. The rule failed both gates. The 21-session return expert led the six diagnostics at 601/1,051 (57.2%). Selecting it after seeing these scores would introduce selection bias. Keep the live policy unchanged.

The [audit](../data/gaspulse/agent.json) includes warm-up and unmatched calls for feedback. The [dashboard summary](../web/data/agent.json) scores only dates from [the original comparison](../data/gaspulse/seven.json). To verify with a Yahoo chart response without writing artifacts, run the following from the repository root.

```sh
uv run python -c 'from pathlib import Path; from gaspulse import study, agent; print(agent.evaluate(study.daily["prices"](Path("chart.json").read_bytes(),study.END+study.DAY))[1])'
```

The existing scheduled study appends an agent vote during the issue window and records each later outcome once. The [live ledger](../data/observatory/gaspulse.json) stores origin dates, issue timestamps, model choices and votes separately from outcomes. A missing vote stays missing. An amended anchor price blocks settlement for review. All measurements use observed trading closes, so seven sessions can exceed a calendar week.

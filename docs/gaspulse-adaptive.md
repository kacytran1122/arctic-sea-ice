# When should we reverse a TTF forecast?

Registered before scoring. Both earlier replays are known. This study tests one rule without tuning. It cannot establish an independent result.

Keep the existing 21-session price direction, estimated confidence and seven-close outcome. Use [the earlier series](gaspulse-before-2022.md) through 2021 and [the original series](gaspulse-reverse.md) from 2022. They start confidence history in 2019 and 2021 respectively. Include the seven late-2021 origins settling in 2022 by applying the earlier confidence history to the existing price ledger. Include all 2020–26 origins with settled outcomes. Use the original archive as frozen, with no future outcomes in features or training. Historical vendor data can include revisions. Contract checks and the exact data vintage at issue time cannot be recovered for most dates.

Use the existing four market states. The trend is the sign of the 21-session log return. Volatility is elevated when 21-session volatility exceeds the median of the previous 252 readings. At each close look back at the last 40 earlier calls with unrounded confidence from 50% to below 55% in the same state, both directions, settled by that close. Start this memory in 2020. Learn from the original direction on every such call regardless of whether we reversed. Reverse a call in that band only with at least 12 matches and at least 60% original errors. Keep the original everywhere else. Confidence describes the original only.

Compare against keeping all calls and reversing every call in the band. Report accuracy, changes, years, states, 252-origin rolling windows above 57.2%, paired 95% block ranges against both policies (21 origins, 10,000 draws, seed 20261229). Overlapping windows are not independent. Require both gain intervals above zero to claim an improvement.

Log a separate live decision for a validated daily call within the original 06:00–12:00 UTC issue window, with no subsequent close, including today's eligible call. Never replace earlier decisions. Learn from the frozen history plus settled paired daily outcomes. Score all three on the same live observations. Keep future results TBA.

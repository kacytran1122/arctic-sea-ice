# Historical simulation of the 252-forecast checkpoint

Registered before computing window statistics. The results of earlier studies are known. This is a retrospective stability check on reused data. No tuning, alternative thresholds or changes to saved forecasts or live validation.

**Primary simulation.** Use the most recent 252 settled seven-session forecasts in the archived [price expert ledger](../data/gaspulse/agent.json) with origins in 2022–26. Apply the [conditional policy](gaspulse-confidence.md) as recorded on matched dates. When the paired archive has no decision, retain the recorded 21-session price forecast, as in live fallback. Validate every paired target and benchmark. Carry prior policy history through each window, never reset or train from later outcomes. This assumes all archived price origins were issuable and cannot reconstruct historical feed interruptions, subsequent corrections or release vintages.

**Comparisons.** Separately repeat the latest 252 and rolling summaries on the original 1,051 benchmark dates (601 correct, rounded to 57.2%) and the 1,046 matched dates. These are coverage diagnostics. Report every contiguous rolling 252-forecast accuracy, how often it exceeded 57.2% (at least 145 correct), and consecutive disjoint blocks aligned from the most recent origin backward, excluding the incomplete initial block. Rolling windows overlap by 251 forecasts. Do not interpret frequencies as independent trials or probabilities of future performance. Even disjoint origin blocks can share price observations.

**Inference.** For latest and disjoint windows use the live checkpoint scorer and its 95% moving-block intervals (21 observations, 10,000 replicates, fixed seed). Report both absolute accuracy and gain over the contemporaneous price model. Distinguish clearing the historical target from having a positive lower bound on paired gain. Neither simulated result advances the independent 252-forecast live counter.

## Results

The latest window covers December 16 2025 through December 16 2026 with final settlement on December 28. The conditional rule and price benchmark both achieved 152/252 (60.3%). The 95% block interval for accuracy spans 47.6% to 72.6%. No override occurred. The paired gain was zero. The absolute target was exceeded but there is no evidence of improvement over price.

| Coverage | Origins | Latest correct | Rolling windows above 57.2% |
|---|---:|---:|---:|
| All price origins | 1,246 | 152/252 | 407/995 |
| Original benchmark dates | 1,051 | 149/252 | 323/800 |
| Matched dates | 1,046 | 148/252 | 318/795 |

The four latest disjoint origin blocks scored 176, 128, 133 and 152 correct in chronological order. Two exceeded 57.2%. In the primary latest window 26 forecasts used price alone due to missing paired data. Rolling accuracy ranged from 45.2% to 69.8%. None of these periods constitutes a new forward test.

Run `uv run python -m gaspulse.checkpoint` to regenerate [the dashboard data](../web/data/checkpoint.json) from the archived decisions. The curve entries contain first origin, last origin, last settlement and number correct. The [tests](../tests/test_checkpoint.py) check the saved output against the live scoring procedure.

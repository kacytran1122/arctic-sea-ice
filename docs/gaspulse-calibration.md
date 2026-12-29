# Walk-forward confidence calibration

Registered before running. The earlier 60.6% and 70.1% estimates are known. Exploratory reuse of the [same archive](gaspulse-accuracy.md). No cutoff search or retries.

Keep every issue and abstention date from the historical accuracy filter. Estimate the chance its direction is correct using prior issued forecasts in the same raw confidence band (60–<70%, 70–<80%, 80–<90%, 90–100%). Use only earlier origins settled through today's close, including prior live outcomes once available. Start each band with 20 pseudo-observations centered halfway between chance and its midpoint. Add one observation per settlement. Estimate p = (prior hits + observed hits) / (20 + observations). The calibration-only model keeps direction. A separate challenger chooses the more likely side, reversing only if p is below 50% and reporting max(p,1-p). Always learn from the original direction.

Replay all 1,246 opportunities and all 995 overlapping 252-date windows. Report coverage, directional accuracy, reversal count, mean confidence, signed gap and Brier score (mean squared error for correctness, lower is better). Count windows with lower Brier score and windows strictly above 57.2%. Success requires reduced absolute overall gap and Brier score, unchanged coverage and all windows above target. Use the existing 21-origin circular block bootstrap for accuracy. No claims of independent windows.

Log both calibrated estimates and challenger direction prospectively alongside the original decision, including abstentions. Same issue window, price validation and seven-session settlement. Never backfill or overwrite earlier calls.

## Results

| Model | Accuracy | Mean confidence | Coverage | Windows above 57.2% |
| --- | ---: | ---: | ---: | ---: |
| Original | 209/345 (60.6%) | 70.1% | 27.7% | 564/995 |
| Calibrated | 209/345 (60.6%) | 64.1% | 27.7% | 564/995 |
| Challenger | 199/345 (57.7%) | 65.1% | 27.7% | 535/995 |

The mean gap fell from +9.5 to +3.5 percentage points. Brier error increased from 0.2401 to 0.2447, improving in only 415 windows. Reversing 22 directions cost 10 net hits. The challenger has the same Brier score as calibration alone because reversing both the probability and the outcome leaves squared error unchanged. The 95% block intervals for accuracy were 48.1–71.3% for the original and 45.0–69.1% for the challenger. Neither met the consistency criterion. The original stays primary. Both experimental estimates are tracked prospectively.

Run `uv run pytest tests/test_calibration.py` to replay [the saved decisions](../data/gaspulse/calibration.json) from the original archive. The live log stores the original estimate in signals.accuracy, the calibrated probability of that direction in signals.calibration.probability, and the challenger direction and confidence in signals.calibration.signal and signals.calibration.confidence.

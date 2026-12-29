# Contract-matched daily direction

Prospective research series registered on 29 December 2026. The prior December 28 reference was revised. Preserve all old calls and exclusions. This separate series uses the frozen 21-session price model on every eligible date. It does not qualify as a selective call, and its results never enter the selective track record.

Use the completed NYMEX TTF=F daily series in EUR. Require a unique match at three decimal places to the same date on one of the next two monthly NYMEX TTF contracts, queried separately through Yahoo Finance. Both lookups must succeed. This detects some roll mismatches, not shared data errors. These are vendor closes, not verified exchange settlements. The contract can change over the horizon.

Issue once between 06:00 and noon UTC on the following calendar day, timestamped when computed. Keep the direction even when confidence is low. Show the original adjusted historical hit rate for comparable price calls, (hits + 10)/(n + 20), as an estimate, never as the calibrated selective score. Use the existing accuracy archive plus settled selective decisions, including shadow outcomes. No retraining on this series.

Score against the seventh subsequent reported TTF=F close, requiring a dated contract match at settlement too. Suspend on any reference revision. Lock the result once scored. Show an estimated date based on weekdays excluding New Year's Day and Christmas. Additional holidays and feed delays may shift it. For the December 28 origin the expected seventh close is January 7 and the first scheduled check is January 8 at 03:17 UTC.

# GasPulse · 252 forward forecasts

Registered 29 December 2026 before the next eligible reference. Freeze the four model rules and the equal-budget, no-stop paper strategy from commit ee21dc29fd3854ff00d00651d7f5aa3c757fc3b7. This is the primary prospective trial. Earlier history, the 28 December reference and every simulation are excluded.

## Enrollment

Use the first 252 distinct, chronological reference closes from 29 December 2026 onward with Original, Fixed reversal, Adaptive and Switch all recorded before entry. One date counts once. Require a matched reference, no later close observed, identical exposure across models, an order and four timestamps between 06:00 UTC inclusive and noon exclusive on the following calendar day. Admit only during that window. Record missed reference dates separately when observed, without reconstructing forecasts. Cap enrollment at 252. Never replace, backfill or delete a member. Waiting for unresolved prices can extend the trial. A later revised reference does not change the locked trade. No early declaration or repeated tests.

[Original](gaspulse-matched.md) uses the 21-session return model with calendar controls. [Fixed](gaspulse-reverse.md) reverses at original estimates in [50%,55%). [Adaptive](gaspulse-adaptive.md) uses the frozen market-state rule. [Switch](gaspulse-selector.md) uses settled disagreements. Keep the existing expanding fits and online updates from settled history. Freeze the algorithms, settings and historical starting archives. No new features, model selection, threshold changes or tuning. File checksums guard the locked implementation and protocol. The existing workflows continue with the same free data.

## Profit and risk

Use [the common risk budget](gaspulse-equal.md). Each trade is capped at one simulated MWh and targets up to €1 per two-standard-deviation move from the last 20 changes. Up to six positions overlap. No stops. This does not cap losses. Use the same single NYMEX contract two calendar months beyond the origin for entry at subsequent close one and exit at close seven. Hold each side independently. Reserve €0.12/MWh round trip (€0.01 fee and €0.05 slippage per side) on each trade. No compounding, financing, margin, tax or liquidity adjustment. Vendor marks and fractional paper positions cannot demonstrate executable returns. Net is compared with staying flat at €0.

Record dated entry and exit marks and lock realized P&L. Count a completed date only with both dated prices and all four outcomes. A continuous-series direction score is separate. Missing marks stay pending and unavailable open totals stay blank on the ledger and display TBA. Suspend the conclusion on unresolved observations. Display realized totals, open liquidation estimates, wins after costs and enrollment progress. Existing live books may continue outside the trial.

## Decision at 252 completed dates

For each model sum net earnings over exactly the locked trades. At completion only, resample the paired vector of trade P&Ls in circular blocks of 21 consecutive origins (12 blocks per draw, 20,000 draws, seed 29). Use the 0.05/4 lower quantile for approximate one-sided family-wise 95% lower bounds against zero across the four candidates. A model passes if its total and lower bound both exceed zero. Otherwise report insufficient evidence. No claim of superiority between models. Dependence beyond a block, market regime changes, execution assumptions and only twelve blocks limit inference. No real orders.

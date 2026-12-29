"""Common sizing-only schedule and paired comparisons. See docs/gaspulse-equal.md."""

import json

import numpy as np

from . import paper, risk, study

ROOT = study.ROOT / "web/data"


def windows(trades, width=252):
    cumulative = np.vstack([np.zeros(4), trades.cumsum(axis=0)])
    totals = cumulative[width:] - cumulative[:-width]
    gaps = totals[:, 1:2] - totals
    return dict(
        n=len(totals),
        wins=(gaps > 1e-8).sum(axis=0).tolist(),
        ties=(np.abs(gaps) <= 1e-8).sum(axis=0).tolist(),
    )


def compare(prices, days, signs, params):
    stats, monthly, _ = risk.simulate(prices, days, signs, params, False, True)
    for key in ("net", "drawdown"):
        np.testing.assert_allclose(
            stats[key],
            json.loads((ROOT / "risk.json").read_text())["sizing"][key],
            rtol=0,
            atol=0.001,
        )
    sides = np.asarray(signs)
    qty = np.array([size for _, size in params])[:, None]
    p = np.asarray(prices)
    trades = qty * (sides * (p[7:] - p[1:-6])[:, None] - paper.COST)
    np.testing.assert_allclose(trades.sum(axis=0), monthly.sum(axis=0))
    years = monthly.reshape(7, 12, 4).sum(axis=1)
    quarters = monthly.reshape(28, 3, 4).sum(axis=1)
    diffs = quarters[:, 1:2] - quarters
    draws = np.random.default_rng(29).integers(28, size=(20000, 28))
    ci = np.quantile(diffs[draws].sum(axis=1), [0.05 / 6, 1 - 0.05 / 6], axis=0)
    leads = years[:, 1] > years[:, [0, 2, 3]].max(axis=1) + 1e-8
    return dict(
        n=len(trades),
        years=years.round(3).tolist(),
        leads=int(leads.sum()),
        different=(sides != sides[:, 1:2]).sum(axis=0).tolist(),
        gap=diffs.sum(axis=0).round(3).tolist(),
        ci=ci.round(3).tolist(),
        windows=windows(trades),
        mean=float(qty.mean()),
        net=stats["net"],
        drawdown=stats["drawdown"],
        curve=stats["curve"],
    )


if __name__ == "__main__":
    study.write(ROOT / "equal.json", compare(*risk.sample()))

"""Earlier TTF replay. Protocol in docs/gaspulse-before-2022.md."""

import hashlib
import json
import sys
from datetime import date
from pathlib import Path

import numpy as np

from . import accuracy, agent, regime, reverse, study

AUDIT = accuracy.DATA / "early_reverse.json"
CARD = study.ROOT / "web/data/early_reverse.json"
CUTOFF = date(2022, 1, 1)


def evaluate(market):
    days = sorted(d for d in market if d < CUTOFF)
    prices = np.array([market[d] for d in days])
    index = {str(d): i for i, d in enumerate(days)}
    signals = dict(agent.signals(days, prices))["return21"]
    rows = {}
    for stamp, r in study.pair(days, prices, signals, 7, test_start=date(2019, 1, 1)):
        state = regime.classify(prices[: index[stamp] + 1])
        choice = accuracy.decide(stamp, r["signal"], state, rows)
        rows[stamp] = dict(
            base=r["signal"],
            actual=r["actual"],
            state=state,
            end=r["end"],
            estimate=choice["estimate"],
            n=choice["n"],
            hits=choice["hits"],
            trial=reverse.direction(r["signal"], choice["estimate"]),
        )
    return rows


def summary(rows):
    data = [(d, r) for d, r in sorted(rows.items()) if "2020" <= d < "2022" and r["end"] < "2022"]
    dates = [d for d, r in data]
    base = np.array([r["base"] == r["actual"] for d, r in data])
    trial = np.array([r["trial"] == r["actual"] for d, r in data])
    ci, gain = reverse.intervals(base, trial)

    def stats(indices):
        a, b = base[indices], trial[indices]
        return dict(
            n=len(a),
            base=int(a.sum()),
            hits=int(b.sum()),
            changed=int((a != b).sum()),
            band=int((b & ~a).sum()),
        )

    curve = []
    for i in range(len(data) - 251):
        block = stats(slice(i, i + 252))
        curve.append([dates[i], dates[i + 251], block["base"], block["hits"], block["changed"]])
    years = {str(year): stats([d.startswith(str(year)) for d in dates]) for year in (2020, 2021)}
    return dict(
        **stats(slice(None)),
        years=years,
        ci=ci,
        gain=gain,
        curve=curve,
        above=sum(p[3] > 0.572 * 252 for p in curve),
        originalAbove=sum(p[2] > 0.572 * 252 for p in curve),
        wins=sum(p[3] > p[2] for p in curve),
        ties=sum(p[3] == p[2] for p in curve),
    )


if __name__ == "__main__":
    if AUDIT.exists() or CARD.exists():
        raise FileExistsError("Use evaluate() and summary() to verify the saved replay")
    market = study.daily["prices"](Path(sys.argv[1]).read_bytes(), CUTOFF)
    if (
        len(market) != 1056
        or min(market) != study.daily["FIRST"]
        or max(market) != date(2021, 12, 31)
    ):
        raise ValueError("Changed history")
    rows = evaluate(market)
    card = summary(rows)
    digest = hashlib.sha256(
        json.dumps([(str(d), v) for d, v in market.items()]).encode()
    ).hexdigest()
    AUDIT.write_text(json.dumps(dict(digest=digest, rows=rows), separators=(",", ":")) + "\n")
    CARD.write_text(json.dumps(card, separators=(",", ":")) + "\n")
    print({k: v for k, v in card.items() if k != "curve"}, len(card["curve"]), card["curve"][-1])

"""Estimate conditional hit rates from settled forecasts. See docs/gaspulse-accuracy.md."""

import json
import sys
from pathlib import Path

import numpy as np

from . import agent, regime, selective, study
from .extended import DATA

AUDIT = DATA / "accuracy.json"
CARD = study.ROOT / "web/data/accuracy.json"


def decide(day, base, state, history):
    # The history includes the shadow price decision even when we abstained.
    prior = [
        r
        for d, r in history.items()
        if d < day and r["end"] <= day and r["base"] == base and r["state"] == state
    ][-126:]
    n = len(prior)
    hits = sum(r["actual"] == base for r in prior)
    estimate = (hits + 10) / (n + 20)
    return dict(
        base=base,
        state=state,
        n=n,
        hits=hits,
        estimate=estimate,
        signal=base if n >= 30 and estimate >= 0.60 else None,
    )


def summary(rows):
    card = selective.summary(rows)
    estimates = [
        r["estimate"] for day, r in rows.items() if day >= "2022-01-01" and r["signal"] is not None
    ]
    card.update(mean=sum(estimates) / len(estimates), empty=sum(n == 0 for n, _ in card["curve"]))
    return card


def evaluate(market):
    prices = np.array(list(market.values()))
    dates = list(map(str, market))
    indices = {d: i for i, d in enumerate(dates)}
    rows = {}
    for d, r in sorted(json.loads(agent.AUDIT.read_text()).items()):
        i = indices[d]
        if dates[i + 7] != r["end"] or (prices[i + 7] > prices[i]) != r["actual"]:
            raise ValueError(f"Changed settlement {d}")
        state = regime.classify(prices[: i + 1])
        base = r["votes"]["return21"]
        decision = (
            decide(d, base, state, rows) if d >= "2022-01-01" else dict(base=base, state=state)
        )
        rows[d] = dict(**decision, actual=r["actual"], end=r["end"])
    return rows, summary(rows)


def update(report, market, now):
    day = max(market)
    stamp = str(day)
    entry = report["calls"].get(stamp)
    if not entry or now.date() != day + study.DAY or now.hour >= 12 or day < study.END:
        return
    signals = entry["signals"]
    if "accuracy" in signals or "agent" not in signals:
        return
    if entry["anchor"] != study.daily["fingerprint"](market[day]):
        return
    history = json.loads(AUDIT.read_text())
    for key, c in sorted(report["calls"].items()):
        old = c["signals"].get("accuracy")
        result = report["scores"].get(key, {}).get("7")
        if old and result:
            history[key] = dict(**old, actual=result["actual"], end=result["end"])
    state = regime.classify(np.array(list(market.values())))
    choice = decide(stamp, signals["agent"]["votes"]["return21"], state, history)
    signals["accuracy"] = dict(issued=now.isoformat(), **choice)


if __name__ == "__main__":
    if AUDIT.exists() or CARD.exists():
        raise FileExistsError("Use evaluate() to verify the replay")
    market = study.daily["prices"](Path(sys.argv[1]).read_bytes(), study.END + study.DAY)
    rows, card = evaluate(market)
    AUDIT.write_text(json.dumps(rows, separators=(",", ":")) + "\n")
    study.write(CARD, card)

"""Selective forecasts. See docs/gaspulse-selective.md."""

import json
import sys
from pathlib import Path

import numpy as np

from . import agent, checkpoint, confidence, study
from .extended import DATA

AUDIT = DATA / "selective.json"
CARD = study.ROOT / "web/data/selective.json"


def margins(market, live=False):
    days = list(market)
    prices = np.array(list(market.values()))
    series = dict(agent.signals(days, prices))["return21"]
    return dict(study.pair(days, prices, series, 7, live, test_start=agent.START, strength=True))


def decision(day, current, prior, conditional):
    sample = [r["strength"] for d, r in prior.items() if d < day and r["end"] <= day][-252:]
    if len(sample) < 160:
        raise ValueError("Insufficient settled history")
    cutoff = float(np.quantile(sample, 0.75))
    strength = current["strength"]
    if not np.isfinite([strength, cutoff]).all():
        raise ValueError("Invalid strength")
    issue = strength > cutoff and current["signal"] == conditional
    return dict(
        strength=strength, cutoff=cutoff, n=len(sample), signal=current["signal"] if issue else None
    )


def intervals(hits, issued):
    rng = np.random.default_rng(20261229)
    n = len(hits)
    samples = []
    for _ in range(100):
        starts = rng.integers(n, size=(100, (n + 20) // 21))
        idx = ((starts[:, :, None] + np.arange(21)) % n).reshape(100, -1)[:, :n]
        sizes = issued[idx].sum(axis=1)
        valid = sizes > 0
        filtered = (hits & issued)[idx].sum(axis=1)[valid] / sizes[valid]
        samples.append(np.column_stack((filtered, filtered - hits[idx].mean(axis=1)[valid])))
    return np.percentile(np.concatenate(samples) * 100, [2.5, 97.5], axis=0).T.round(4).tolist()


def summary(rows):
    data = [r for d, r in sorted(rows.items()) if d >= "2022-01-01"]
    hits = np.array([r["base"] == r["actual"] for r in data])
    issued = np.array([r["signal"] is not None for r in data])
    ref = json.loads(checkpoint.CARD.read_text())["all"]["curve"]
    curve = []
    for i, r in enumerate(data[251:]):
        window = slice(i, i + 252)
        count = int(issued[window].sum())
        correct = int((issued[window] & hits[window]).sum())
        if [r["end"], int(hits[window].sum())] != ref[i][2:]:
            raise ValueError("Changed rolling window")
        curve.append([count, correct])
    if len(curve) != 995:
        raise ValueError("Incomplete simulation")
    ci, gain = intervals(hits, issued)
    return dict(
        n=len(data),
        issued=int(issued.sum()),
        hits=int((issued & hits).sum()),
        base=int(hits.sum()),
        ci=ci,
        gain=gain,
        curve=curve,
        exceeded=sum(h > 0.572 * k for k, h in curve),
        thin=sum(k < 30 for k, h in curve),
    )


def evaluate(market):
    archived = json.loads(agent.AUDIT.read_text())
    conditional = json.loads(confidence.AUDIT.read_text())
    rows = {}
    for day, r in margins(market).items():
        old = archived[day]
        if (r["signal"], r["end"], r["actual"]) != (
            old["votes"]["return21"],
            old["end"],
            old["actual"],
        ):
            raise ValueError(f"Changed expert forecast or outcome {day}")
        if day < "2022-01-01":
            rows[day] = dict(strength=r["strength"], end=r["end"])
            continue
        outcome = conditional.get(day, {}).get("signal", r["signal"])
        choice = decision(day, r, rows, outcome)
        rows[day] = dict(**choice, base=r["signal"], end=r["end"], actual=r["actual"])
    return rows, summary(rows)


def update(report, market, now):
    days = list(market)
    day = days[-1]
    stamp = str(day)
    progress = {}
    index = {str(t): i for i, t in enumerate(days)}
    history = json.loads(AUDIT.read_text())
    for key, c in sorted(report["calls"].items()):
        i = index.get(key)
        result = report["scores"].get(key, {}).get("7")
        old = c["signals"].get("selective")
        if result:
            if old:
                history[key] = dict(strength=old["strength"], end=result["end"])
        elif i is None or study.daily["fingerprint"](market[days[i]]) != c["anchor"]:
            progress[key] = None
        else:
            progress[key] = len(days) - i - 1
    report["progress7"] = progress
    entry = report["calls"].get(stamp)
    if not entry or now.date() != day + study.DAY or now.hour >= 12 or day < study.END:
        return
    signals = entry["signals"]
    if "selective" in signals or "confidence" not in signals or progress.get(stamp) != 0:
        return
    current = margins(market, True)[stamp]
    if current["signal"] != signals["confidence"]["base"]:
        raise ValueError("Changed reference forecast")
    choice = decision(
        stamp, current, dict(sorted(history.items())), signals["confidence"]["signal"]
    )
    signals["selective"] = dict(issued=now.isoformat(), **choice)


if __name__ == "__main__":
    if AUDIT.exists() or CARD.exists():
        raise FileExistsError("Use evaluate() to verify the archived replay")
    market = study.daily["prices"](Path(sys.argv[1]).read_bytes(), study.END + study.DAY)
    rows, card = evaluate(market)
    AUDIT.write_text(json.dumps(rows, separators=(",", ":")) + "\n")
    study.write(CARD, card)

"""Price-first selection. See docs/gaspulse-confidence.md."""

import json
from math import sqrt

import numpy as np

from . import regime, study
from .extended import DATA, score

AUDIT = DATA / "confidence.json"
CARD = study.ROOT / "web/data/confidence.json"
CHECKPOINT = 252


def lower(wins, n):
    if not n:
        return 0.0
    z = 1.96
    p = wins / n
    return (p + z * z / (2 * n) - z * sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / (1 + z * z / n)


def decide(day, state, base, physical, history):
    cutoff = day
    wins = n = 0
    for origin, r in reversed(history.items()):
        if r["state"] != state or r["physical"] is None or r["physical"] == r["base"]:
            continue
        if r["end"] > cutoff:
            continue
        wins += int(r["physical"] == r["actual"])
        n += 1
        cutoff = origin
        if n == 60:
            break
    bound = lower(wins, n)
    use = physical is not None and physical != base and n >= 12 and bound > 0.5
    return dict(
        state=state,
        base=base,
        physical=physical,
        signal=physical if use else base,
        switched=use,
        n=n,
        wins=wins,
        lower=bound,
    )


def summary(rows):
    result = score(rows, True)
    changes = [r for r in rows.values() if r["switched"]]
    result.update(
        changed=len(changes),
        corrected=sum(r["signal"] == r["actual"] for r in changes),
        disagreements=sum(
            r["physical"] is not None and r["physical"] != r["base"] for r in rows.values()
        ),
        passes=result["signal"] / len(rows) > 0.572 and result["gainCI"][0] > 0,
    )
    return result


def diagnostics(rows):
    peaks = {}
    for year in sorted({d[:4] for d in rows}):
        eligible = [
            r["lower"]
            for d, r in rows.items()
            if d.startswith(year) and r["base"] != r["physical"] and r["n"] >= 12
        ]
        peaks[year] = dict(n=len(eligible), peak=max(eligible, default=None))
    return peaks


def evaluate():
    history = {}
    for day, r in sorted(json.loads(regime.AUDIT.read_text()).items()):
        choice = decide(day, r["state"], r["base"], r["physical"], history)
        history[day] = dict(**choice, end=r["end"], actual=r["actual"])
    if len(history) != 1046:
        raise ValueError("Incomplete history")
    return history, dict(summary(history), years=diagnostics(history))


def settled(report, limit=None):
    calls = [
        (day, c["signals"]["confidence"])
        for day, c in sorted(report["calls"].items())
        if "confidence" in c["signals"]
    ]
    return {
        day: dict(**v, end=r["end"], actual=r["actual"])
        for day, v in calls[:limit]
        if (r := report["scores"].get(day, {}).get("7"))
    }


def update(report, market, now):
    if "forwardTest" not in report:
        first = settled(report, CHECKPOINT)
        if len(first) == CHECKPOINT:
            report["forwardTest"] = summary(first)
    day = max(market)
    stamp = str(day)
    entry = report["calls"].get(stamp)
    if not entry or now.date() != day + study.DAY or now.hour >= 12 or day < study.END:
        return
    signals = entry["signals"]
    if "confidence" in signals or "agent" not in signals:
        return
    if entry["anchor"] != study.daily["fingerprint"](market[day]):
        report["overrideBlocked"] = stamp
        return
    state = regime.classify(np.array(list(market.values())))
    history = json.loads(AUDIT.read_text()) | settled(report)
    choice = decide(
        stamp,
        state,
        signals["agent"]["votes"]["return21"],
        signals.get("physical", {}).get("signal"),
        dict(sorted(history.items())),
    )
    signals["confidence"] = dict(issued=now.isoformat(), **choice)
    report.pop("overrideBlocked", None)


if __name__ == "__main__":
    if AUDIT.exists() or CARD.exists():
        raise FileExistsError("Use evaluate() to verify the replay")
    rows, card = evaluate()
    AUDIT.write_text(json.dumps(rows, separators=(",", ":")) + "\n")
    study.write(CARD, card)

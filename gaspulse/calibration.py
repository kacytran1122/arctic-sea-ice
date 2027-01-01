"""Frozen calibration protocol in docs/gaspulse-calibration.md."""

import json

import numpy as np

from . import accuracy, selective, study

CARD = study.ROOT / "web/data/calibration.json"
AUDIT = accuracy.DATA / "calibration.json"


def band(p):
    return sum(p >= edge for edge in (0.7, 0.8, 0.9))


def decide(day, decision, history):
    side = decision["signal"]
    if side is None:
        return dict(signal=None, probability=None, confidence=None)
    group = band(decision["estimate"])
    sample = [
        r["actual"] == r["signal"]
        for d, r in history.items()
        if d < day
        and r.get("signal") is not None
        and r["end"] <= day
        and band(r["estimate"]) == group
    ]
    prior = (0.50 + 0.65 + group * 0.10) / 2
    p = (20 * prior + sum(sample)) / (20 + len(sample))
    return dict(
        signal=side if p >= 0.5 else not side,
        probability=p,
        confidence=max(p, 1 - p),
        n=len(sample),
        hits=sum(sample),
    )


def evaluate():
    history = json.loads(accuracy.AUDIT.read_text())
    rows = {}
    metrics = []
    for day, r in sorted(history.items()):
        if day < "2022-01-01":
            continue
        choice = decide(day, r, history)
        rows[day] = choice
        if choice["signal"] is None:
            metrics.append([0] * 7)
            continue
        hit = int(r["signal"] == r["actual"])
        win = int(choice["signal"] == r["actual"])
        metrics.append(
            [
                1,
                win,
                r["estimate"],
                choice["probability"],
                choice["confidence"],
                (r["estimate"] - hit) ** 2,
                (choice["probability"] - hit) ** 2,
            ]
        )
    data = np.array(metrics)
    issued, hits, raw, prob, confidence, before, after = data.sum(axis=0).tolist()
    ref = json.loads(accuracy.CARD.read_text())
    curve = []
    for i, (count, _) in enumerate(ref["curve"]):
        n, k, _, _, _, b, a = data[i : i + 252].sum(axis=0).tolist()
        if count != n or n == 0:
            raise ValueError("Coverage mismatch")
        curve.append([int(n), int(k), b / n, a / n])
    if len(data) != 1246 or len(curve) != 995:
        raise ValueError("Incomplete replay")
    ci, _ = selective.intervals(data[:, 1].astype(bool), data[:, 0].astype(bool))
    return rows, dict(
        curve=curve,
        issued=int(issued),
        hits=int(hits),
        ci=ci,
        raw=raw / issued,
        probability=prob / issued,
        confidence=confidence / issued,
        before=before / issued,
        after=after / issued,
        changed=sum(r["signal"] != history[d]["signal"] for d, r in rows.items()),
        exceeded=sum(k > 0.572 * n for n, k, _, _ in curve),
        improved=sum(a < b for _, _, b, a in curve),
    )


def update(report, market, now):
    day = max(market)
    key = str(day)
    entry = report["calls"].get(key)
    if not entry or day < study.END or now.date() != day + study.DAY or now.hour >= 12:
        return
    signals = entry["signals"]
    if (
        "calibration" in signals
        or "accuracy" not in signals
        or entry["anchor"] != study.daily["fingerprint"](market[day])
    ):
        return
    history = json.loads(accuracy.AUDIT.read_text())
    for d, c in report["calls"].items():
        old = c["signals"].get("accuracy")
        result = report["scores"].get(d, {}).get("7")
        if old and result:
            history[d] = dict(**old, end=result["end"], actual=result["actual"])
    signals["calibration"] = dict(
        issued=now.isoformat(), **decide(key, signals["accuracy"], history)
    )


if __name__ == "__main__":
    if CARD.exists() or AUDIT.exists():
        raise FileExistsError("Use evaluate() to verify")
    rows, card = evaluate()
    AUDIT.write_text(json.dumps(rows, separators=(",", ":")) + "\n")
    study.write(CARD, card)
    print({k: v for k, v in card.items() if k != "curve"})

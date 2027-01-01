"""See docs/gaspulse-reverse.md. Original calls remain frozen."""

import json

import numpy as np

from . import accuracy, daily_replay, study

CARD = study.ROOT / "web/data/reverse.json"


def direction(signal, confidence):
    return not signal if 0.50 <= confidence < 0.55 else signal


def intervals(original, trial):
    rng = np.random.default_rng(20261229)
    n = len(trial)
    draws = []
    for _ in range(100):
        starts = rng.integers(n, size=(100, (n + 20) // 21))
        idx = ((starts[:, :, None] + np.arange(21)) % n).reshape(100, -1)[:, :n]
        rate = trial[idx].mean(axis=1)
        draws.append(np.column_stack((rate, rate - original[idx].mean(axis=1))))
    return np.percentile(np.concatenate(draws) * 100, [2.5, 97.5], axis=0).T.round(4).tolist()


def evaluate():
    archive = json.loads(accuracy.AUDIT.read_text())
    ref = json.loads(daily_replay.CARD.read_text())
    rows = [r for day, r in sorted(archive.items()) if day >= "2022-01-01"]
    base = np.array([r["base"] == r["actual"] for r in rows])
    trial = np.array([direction(r["base"], r["estimate"]) == r["actual"] for r in rows])
    flipped = trial != base
    curve = []
    for i in range(len(rows) - 251):
        window = slice(i, i + 252)
        a, b, n = (int(x[window].sum()) for x in [base, trial, flipped])
        if [a, 252] != ref["all"]["curve"][i] or n != ref["nearby"]["curve"][i][1]:
            raise ValueError("Mismatched daily window")
        curve.append([a, b, n])
    if len(curve) != 995:
        raise ValueError("Incomplete replay")
    ci, gain = intervals(base, trial)
    return dict(
        n=len(rows),
        base=int(base.sum()),
        hits=int(trial.sum()),
        changed=int(flipped.sum()),
        band=int(trial[flipped].sum()),
        ci=ci,
        gain=gain,
        curve=curve,
        above=sum(b > 252 * 0.572 for a, b, n in curve),
        originalAbove=sum(a > 252 * 0.572 for a, b, n in curve),
        wins=sum(b > a for a, b, n in curve),
        ties=sum(b == a for a, b, n in curve),
    )


def update(report, market, now):
    day = max(market)
    key = str(day)
    row = report.get("matched", {}).get(key)
    if (
        not row
        or key in report.get("reverse", {})
        or now.date() != day + study.DAY
        or not 6 <= now.hour < 12
        or row["progress"] != 0
        or row.get("suspended")
        or "result" in row
        or row["anchor"] != study.daily["fingerprint"](market[day])
    ):
        return
    report.setdefault("reverse", {})[key] = dict(
        issued=now.isoformat(), signal=direction(row["signal"], row["confidence"])
    )


if __name__ == "__main__":
    card = evaluate()
    print({k: v for k, v in card.items() if k != "curve"}, card["curve"][-1])
    CARD.write_text(json.dumps(card, separators=(",", ":")) + "\n")

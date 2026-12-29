"""Predeclared market-state reversal. See docs/gaspulse-adaptive.md."""

import json

import numpy as np

from . import accuracy, early_reverse, regime, reverse, study

AUDIT = accuracy.DATA / "adaptive.json"
CARD = study.ROOT / "web/data/adaptive.json"


def eligible(p):
    return 0.50 <= p < 0.55


def decide(day, base, estimate, state, history):
    sample = [
        r
        for d, r in sorted(history.items())
        if d < day and r["end"] <= day and r["state"] == state and eligible(r["estimate"])
    ][-40:]
    errors = sum(r["base"] != r["actual"] for r in sample)
    change = eligible(estimate) and len(sample) >= 12 and errors * 5 >= 3 * len(sample)
    return dict(signal=not base if change else base, state=state, n=len(sample), errors=errors)


def evaluate():
    early = json.loads(early_reverse.AUDIT.read_text())["rows"]
    recent = json.loads(accuracy.AUDIT.read_text())
    records = {}
    for day in sorted(set(early) | set(recent)):
        if day < "2020":
            continue
        r = early[day] if day in early else recent[day]
        if (
            day in recent
            and day in early
            and any(r[k] != recent[day][k] for k in ("base", "actual", "state", "end"))
        ):
            raise ValueError("Inconsistent price ledger")
        past = early if day < "2022" else recent
        estimate = accuracy.decide(day, r["base"], r["state"], past)["estimate"]
        if "estimate" in r and estimate != r["estimate"]:
            raise ValueError("Confidence mismatch")
        choice = decide(day, r["base"], estimate, r["state"], records)
        records[day] = dict(
            **choice,
            base=r["base"],
            estimate=estimate,
            actual=r["actual"],
            end=r["end"],
            fixed=reverse.direction(r["base"], estimate),
        )
        if day not in early and day < "2022":
            early[day] = r
    return records


def summary(records):
    dates = sorted(records)
    rows = [records[d] for d in dates]
    base, fixed, agent = [
        np.array([r[k] == r["actual"] for r in rows]) for k in ("base", "fixed", "signal")
    ]

    def stats(idx):
        a, b, c = base[idx], fixed[idx], agent[idx]
        return dict(
            n=len(a),
            base=int(a.sum()),
            fixed=int(b.sum()),
            hits=int(c.sum()),
            band=int((a != b).sum()),
            changed=int((a != c).sum()),
            won=int((c & ~a).sum()),
        )

    years = {year: stats([d[:4] == year for d in dates]) for year in sorted({d[:4] for d in dates})}
    states = {
        state: stats([r["state"] == state for r in rows])
        for state in sorted({r["state"] for r in rows})
    }
    curve = []
    for i in range(len(rows) - 251):
        s = stats(slice(i, i + 252))
        curve.append([dates[i], dates[i + 251], s["base"], s["fixed"], s["hits"]])
    ci, gain = reverse.intervals(base, agent)
    _, vs_fixed = reverse.intervals(fixed, agent)
    return dict(
        **stats(slice(None)),
        years=years,
        states=states,
        ci=ci,
        gain=gain,
        vsFixed=vs_fixed,
        curve=curve,
        above=[sum(row[k] > 252 * 0.572 for row in curve) for k in (2, 3, 4)],
    )


def update(report, market, now):
    day = max(market)
    key = str(day)
    row = report.get("matched", {}).get(key)
    if (
        not row
        or key in report.get("adaptive", {})
        or now.date() != day + study.DAY
        or not 6 <= now.hour < 12
        or row["progress"]
        or row.get("suspended")
        or "result" in row
        or row["anchor"] != study.daily["fingerprint"](market[day])
    ):
        return
    history = json.loads(AUDIT.read_text())
    for d, call in report.get("adaptive", {}).items():
        old = report["matched"][d]
        if "result" in old and not old.get("suspended"):
            r = old["result"]
            history[d] = dict(
                state=call["state"],
                base=old["signal"],
                estimate=old["confidence"],
                end=r["end"],
                actual=r["actual"],
            )
    state = regime.classify(np.array([market[d] for d in sorted(market)]))
    choice = decide(key, row["signal"], row["confidence"], state, history)
    report.setdefault("adaptive", {})[key] = dict(issued=now.isoformat(), **choice)


if __name__ == "__main__":
    if CARD.exists() or AUDIT.exists():
        raise FileExistsError("Use evaluate() and summary() to verify the replay")
    records = evaluate()
    card = summary(records)
    print({k: v for k, v in card.items() if k != "curve"}, len(card["curve"]), card["curve"][-1])
    for path, data in [(AUDIT, records), (CARD, card)]:
        path.write_text(json.dumps(data, separators=(",", ":")) + "\n")

"""Fixed online model selection. See docs/gaspulse-selector.md."""

import json

import numpy as np

from . import accuracy, adaptive, reverse, study

AUDIT = accuracy.DATA / "selector.json"
CARD = study.ROOT / "web/data/selector.json"
MODELS = ("fixed", "base", "signal")


def decide(day, row, history):
    sample = [
        r
        for d, r in sorted(history.items())
        if d < day and r["end"] <= day and r["fixed"] != r["base"]
    ][-40:]
    scores = {
        k: sum(1 + int(r["state"] == row["state"]) for r in sample if r[k] == r["actual"])
        for k in MODELS
    }
    best = max(MODELS, key=scores.get) if len(sample) >= 12 else "fixed"
    if row["base"] == row["fixed"] == row["signal"]:
        best = "consensus"
    return dict(
        choice=best,
        signal=row["base"] if best == "consensus" else row[best],
        n=len(sample),
        scores=scores,
    )


def evaluate():
    history = json.loads(adaptive.AUDIT.read_text())
    choices = {d: decide(d, r, history) for d, r in history.items()}
    return choices, summary(history, choices)


def summary(history, choices):
    dates = sorted(history)
    rows = [history[d] for d in dates]
    base, fixed, prior = [
        np.array([r[k] == r["actual"] for r in rows]) for k in ("base", "fixed", "signal")
    ]
    selected = np.array([choices[d]["signal"] == history[d]["actual"] for d in dates])

    def stats(i):
        return dict(
            n=len(base[i]),
            base=int(base[i].sum()),
            fixed=int(fixed[i].sum()),
            adaptive=int(prior[i].sum()),
            hits=int(selected[i].sum()),
        )

    years = {y: stats([d[:4] == y for d in dates]) for y in sorted({d[:4] for d in dates})}
    states = {s: stats([r["state"] == s for r in rows]) for s in sorted({r["state"] for r in rows})}
    curve = []
    for i in range(len(rows) - 251):
        w = stats(slice(i, i + 252))
        curve.append([dates[i], dates[i + 251], w["base"], w["fixed"], w["adaptive"], w["hits"]])
    if len(curve) != 1500 or int(fixed.sum()) != 1030:
        raise ValueError("Unexpected archive")
    ci, gain = reverse.intervals(fixed, selected)
    return dict(
        **stats(slice(None)),
        years=years,
        states=states,
        curve=curve,
        ci=ci,
        gain=gain,
        vsOriginal=reverse.intervals(base, selected)[1],
        vsAdaptive=reverse.intervals(prior, selected)[1],
        above=[sum(row[k] > 252 * 0.588 for row in curve) for k in range(2, 6)],
        wins=sum(row[5] > row[3] for row in curve),
        ties=sum(row[5] == row[3] for row in curve),
        changed=int((selected != fixed).sum()),
        corrected=int((selected & ~fixed).sum()),
        choices={
            k: sum(c["choice"] == k for c in choices.values()) for k in (*MODELS, "consensus")
        },
    )


def live_row(report, key):
    cond = report["adaptive"][key]
    return dict(
        base=report["matched"][key]["signal"],
        fixed=report["reverse"][key]["signal"],
        signal=cond["signal"],
        state=cond["state"],
    )


def update(report, market, now):
    day = max(market)
    key = str(day)
    row = report.get("matched", {}).get(key)
    if (
        not row
        or key in report.get("selector", {})
        or now.date() != day + study.DAY
        or not 6 <= now.hour < 12
        or row["progress"]
        or row.get("suspended")
        or "result" in row
        or key not in report.get("reverse", {})
        or key not in report.get("adaptive", {})
        or row["anchor"] != study.daily["fingerprint"](market[day])
    ):
        return
    history = json.loads(adaptive.AUDIT.read_text())
    for d in report.get("selector", {}):
        old = report["matched"][d]
        if "result" in old and not old.get("suspended"):
            result = old["result"]
            history[d] = dict(**live_row(report, d), end=result["end"], actual=result["actual"])
    choice = decide(key, live_row(report, key), history)
    report.setdefault("selector", {})[key] = dict(issued=now.isoformat(), **choice)


if __name__ == "__main__":
    if CARD.exists() or AUDIT.exists():
        raise FileExistsError("Use evaluate() to verify")
    choices, card = evaluate()
    print(
        {k: v for k, v in card.items() if k not in ("curve", "states", "years")}, card["curve"][-1]
    )
    for path, data in [(AUDIT, choices), (CARD, card)]:
        path.write_text(json.dumps(data, separators=(",", ":")) + "\n")

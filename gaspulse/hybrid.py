"""Seven-session stacked forecasts. Protocol in docs/gaspulse-hybrid.md."""

import json
from datetime import UTC, datetime

import numpy as np

from . import agent, fundamentals, study
from .extended import DATA, score

AUDIT = DATA / "hybrid.json"
CARD = study.ROOT / "web/data/hybrid.json"
PRICE = agent.NAMES[1:]


def features(observed, experts):
    days = sorted(observed.keys() & experts.keys())
    return {
        day: [1 if experts[day]["votes"][k] else -1 for k in PRICE]
        + [observed[day][k] - observed[days[i - 21]][k] for k in fundamentals.KEYS]
        for i, day in enumerate(days)
        if i >= 21
    }


def predict(day, x, targets):
    train = [k for k in x if k < day and k in targets and targets[k]["end"] <= day]
    if len(train) < 100:
        raise ValueError("Insufficient settled history")
    raw = np.array([x[k] for k in train], dtype=float)
    center = raw.mean(axis=0)
    scale = raw.std(axis=0)
    scale[scale == 0] = 1
    z = (raw - center) / scale
    today = (np.array(x[day]) - center) / scale
    y = np.array([1.0 if targets[k]["actual"] else -1.0 for k in train])
    if not np.isfinite(z).all() or not np.isfinite(today).all():
        raise ValueError("Invalid model inputs")

    def classify(width):
        design = z[:, :width]
        weights = np.linalg.solve(
            design.T @ design + 100 * np.eye(width), design.T @ (y - y.mean())
        )
        return bool(y.mean() + today[:width] @ weights > 0)

    return dict(signal=classify(z.shape[1]), control=classify(len(PRICE)), n=len(train))


def summary(rows):
    card = score(rows, True)
    control = score({k: dict(r, base=r["control"]) for k, r in rows.items()}, True)
    card["control"] = control["base"]
    card["controlCI"] = control["gainCI"]
    card["passes"] = card["signal"] / card["n"] > 0.572 and card["gainCI"][0] > 0
    card["incremental"] = card["controlCI"][0] > 0
    card["years"] = {
        y: score({d: r for d, r in rows.items() if d.startswith(y)})
        for y in sorted({k[:4] for k in rows})
    }
    switches = [r for r in rows.values() if r["signal"] != r["base"]]
    card["changed"] = len(switches)
    card["corrected"] = sum(r["signal"] == r["actual"] for r in switches)
    return card


def evaluate():
    experts = json.loads(agent.AUDIT.read_text())
    observed = json.loads(fundamentals.INPUTS.read_text())
    x = features(observed, experts)
    reference = json.loads(fundamentals.AUDIT.read_text())["rows"]
    rows = {}
    for day, r in sorted(reference.items()):
        old = experts[day]
        if (old["actual"], old["end"], old["votes"]["return21"]) != (
            r["actual"],
            r["end"],
            r["base"],
        ):
            raise ValueError("Changed reference")
        rows[day] = dict(
            **predict(day, x, experts), base=r["base"], end=r["end"], actual=r["actual"]
        )
    if len(rows) != 1046:
        raise ValueError("Incomplete comparison")
    return rows, summary(rows)


def lock(report, market, now):
    day = max(market)
    stamp = str(day)
    entry = report["calls"].get(stamp)
    if not entry or now.date() != day + study.DAY or now.hour >= 12 or day < study.END:
        return
    signals = entry["signals"]
    if "hybrid" in signals or "agent" not in signals or "physical" not in signals:
        return
    if entry["anchor"] != study.daily["fingerprint"](market[day]):
        raise ValueError("Revised reference close")
    experts = json.loads(agent.AUDIT.read_text())
    observed = json.loads(fundamentals.INPUTS.read_text())
    targets = experts.copy()
    for k, c in report["calls"].items():
        inputs = c["signals"]
        if "agent" not in inputs or "physical" not in inputs:
            continue
        experts[k] = inputs["agent"]
        observed[k] = inputs["physical"]["inputs"]
        settled = report["scores"].get(k, {}).get("7")
        if settled:
            targets[k] = settled
    result = predict(stamp, features(observed, experts), targets)
    issued = datetime.now(UTC)
    if issued.date() != day + study.DAY or issued.hour >= 12:
        raise ValueError("Issue window closed")
    signals["hybrid"] = dict(
        issued=issued.isoformat(), base=experts[stamp]["votes"]["return21"], **result
    )


if __name__ == "__main__":
    if AUDIT.exists() or CARD.exists():
        raise FileExistsError("Use evaluate() to verify the archived backtest")
    rows, card = evaluate()
    AUDIT.write_text(json.dumps(rows, separators=(",", ":")) + "\n")
    study.write(CARD, card)

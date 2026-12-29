"""Select an archived price or fundamentals forecast. See docs/gaspulse-regime.md."""

import json
import sys
from pathlib import Path

import numpy as np

from . import agent, fundamentals, study
from .extended import DATA, score

AUDIT = DATA / "regime.json"
CARD = study.ROOT / "web/data/regime.json"


def classify(prices):
    if len(prices) < 274 or not np.all(np.isfinite(prices) & (prices > 0)):
        raise ValueError("Incomplete TTF window")
    logs = np.log(prices[-274:])
    vol = np.lib.stride_tricks.sliding_window_view(np.diff(logs), 21).std(axis=1)
    trend = "positive" if logs[-1] > logs[-22] else "nonpositive"
    risk = "elevated" if vol[-1] > np.median(vol[:-1]) else "normal"
    return f"{trend}-{risk}"


def decide(day, state, base, physical, history):
    recent = [
        r for r in history if r["end"] <= day and r["state"] == state and r["base"] != r["physical"]
    ][-60:]
    wins = sum(r["physical"] == r["actual"] for r in recent)
    use = len(recent) >= 12 and 2 * wins - len(recent) >= 3
    return dict(
        state=state,
        base=base,
        physical=physical,
        signal=physical if use else base,
        selected="fundamentals" if use else "price",
        n=len(recent),
        wins=wins,
    )


def breakdown(rows):
    card = score(rows)
    changes = [r for r in rows.values() if r["signal"] != r["base"]]
    card.update(
        changed=len(changes),
        corrected=sum(r["signal"] == r["actual"] for r in changes),
        preferred=sum(r["selected"] == "fundamentals" for r in rows.values()),
        physical=sum(r["physical"] == r["actual"] for r in rows.values()),
    )
    return card


def summary(rows):
    card = score(rows, True) | breakdown(rows)
    card["passes"] = card["signal"] / card["n"] > 0.572 and card["gainCI"][0] > 0
    card["states"] = {
        s: breakdown({d: r for d, r in rows.items() if r["state"] == s})
        for s in sorted({r["state"] for r in rows.values()})
    }
    card["years"] = {
        y: breakdown({d: r for d, r in rows.items() if d.startswith(y)})
        for y in sorted({d[:4] for d in rows})
    }
    return card


def evaluate(market):
    days = list(map(str, market))
    prices = np.array(list(market.values()))
    idx = {d: i for i, d in enumerate(days)}
    reference = json.loads(fundamentals.AUDIT.read_text())["rows"]
    benchmark = json.loads(agent.AUDIT.read_text())
    rows = {}
    for day, r in sorted(reference.items()):
        i = idx[day]
        if (days[i + 7], bool(prices[i + 7] > prices[i]), benchmark[day]["votes"]["return21"]) != (
            r["end"],
            r["actual"],
            r["base"],
        ):
            raise ValueError(f"Changed reference {day}")
        state = classify(prices[: i + 1])
        choice = decide(day, state, r["base"], r["signal"], rows.values())
        rows[day] = dict(**choice, actual=r["actual"], end=r["end"])
    if len(rows) != 1046:
        raise ValueError("Incomplete comparison")
    return rows, summary(rows)


def lock(report, market, now):
    day = max(market)
    stamp = str(day)
    state = classify(np.array(list(market.values())))
    report["marketState"] = dict(day=stamp, state=state)
    report.pop("regimeFailed", None)
    entry = report["calls"].get(stamp)
    if not entry or now.date() != day + study.DAY or now.hour >= 12 or day < study.END:
        return
    signals = entry["signals"]
    if "regime" in signals or "physical" not in signals or "agent" not in signals:
        return
    if entry["anchor"] != study.daily["fingerprint"](market[day]):
        raise ValueError("Changed anchor")
    history = list(json.loads(AUDIT.read_text()).values())
    for key, c in sorted(report["calls"].items()):
        old = c["signals"].get("regime")
        settled = report["scores"].get(key, {}).get("7")
        if old and settled and key < stamp:
            history.append(dict(**old, actual=settled["actual"], end=settled["end"]))
    choice = decide(
        stamp, state, signals["agent"]["votes"]["return21"], signals["physical"]["signal"], history
    )
    signals["regime"] = dict(issued=now.isoformat(), **choice)


if __name__ == "__main__":
    if AUDIT.exists() or CARD.exists():
        raise FileExistsError("Use evaluate to verify the replay")
    market = study.daily["prices"](Path(sys.argv[1]).read_bytes(), study.END + study.DAY)
    rows, card = evaluate(market)
    AUDIT.write_text(json.dumps(rows, separators=(",", ":")) + "\n")
    study.write(CARD, card)

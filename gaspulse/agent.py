"""Bounded, full-feedback expert selection. See docs/gaspulse-agent.md."""

import json
import sys
from collections import deque
from datetime import date
from pathlib import Path

import numpy as np

from . import study
from .extended import DATA, score

N = 126
START = date(2021, 1, 1)
NAMES = ("flat", "return5", "return21", "vol5", "vol21", "gap5", "gap21")
AUDIT = DATA / "agent.json"
CARD = study.ROOT / "web/data/agent.json"


def signals(days, values):
    if days != sorted(set(days)) or not np.all(np.isfinite(values) & (values > 0)):
        raise ValueError("Invalid price history")
    logs = np.log(values)
    changes = np.diff(logs)
    for w in (5, 21):
        windows = np.lib.stride_tricks.sliding_window_view
        dates = [str(d) for d in days[w:]]
        for name, x in (
            ("return", logs[w:] - logs[:-w]),
            ("vol", windows(changes, w).std(axis=1)),
            ("gap", logs[w:] - windows(logs, w).mean(axis=1)[1:]),
        ):
            yield name + str(w), dict(zip(dates, x, strict=True))


def experts(market, live=False):
    days = list(market)
    values = np.array(list(market.values()))
    rows = {}
    for name, series in signals(days, values):
        for stamp, r in study.pair(days, values, series, 7, live, test_start=START):
            row = rows.setdefault(stamp, dict(votes={"flat": False}))
            row["votes"][name] = r["signal"]
            if not live:
                row.update(actual=r["actual"], end=r["end"])
    return rows


def choose(memory):
    if len(memory) != N:
        raise ValueError("Need 126 settled outcomes")
    return max(NAMES, key=lambda k: sum(r["votes"][k] == r["actual"] for r in memory))


def policy(rows):
    waiting = deque()
    memory = deque(maxlen=N)
    for day, row in sorted(rows.items()):
        while waiting and waiting[0]["end"] <= day:
            memory.append(waiting.popleft())
        if len(memory) == N:
            k = choose(memory)
            row.update(choice=k, signal=row["votes"][k], base=False)
        waiting.append(row)


def evaluate(market):
    rows = experts(market)
    policy(rows)
    reference = json.loads((DATA / "seven.json").read_text())
    paired = {}
    for day, r in reference.items():
        x = rows[day]
        if (x["end"], x["actual"]) != (r["end"], r["actual"]):
            raise ValueError(f"Changed target {day}")
        paired[day] = x
    card = score(paired, True)
    card["hits"] = {k: sum(r["votes"][k] == r["actual"] for r in paired.values()) for k in NAMES}
    card["choices"] = {k: sum(r["choice"] == k for r in paired.values()) for k in NAMES}
    card["passes"] = card["gainCI"][0] > 0 and card["signal"] / card["n"] > 0.54
    return rows, card


def lock(report, market, now):
    day = max(market)
    stamp = str(day)
    entry = report["calls"].get(stamp)
    if not entry or now.date() != day + study.DAY or now.hour >= 12 or day < study.END:
        return
    if "agent" in entry["signals"] or entry["anchor"] != study.daily["fingerprint"](market[day]):
        return
    history = json.loads(AUDIT.read_text())
    memory = deque((r for _, r in sorted(history.items()) if r["end"] <= stamp), maxlen=N)
    for key, c in sorted(report["calls"].items()):
        actual = report["scores"].get(key, {}).get("7")
        old = c["signals"].get("agent")
        if old and actual and actual["end"] <= stamp:
            memory.append(dict(votes=old["votes"], actual=actual["actual"]))
    k = choose(memory)
    votes = experts(market, True)[stamp]["votes"]
    entry["signals"]["agent"] = dict(
        issued=now.isoformat(),
        choice=k,
        votes=votes,
        calls={"7": dict(signal=votes[k], base=False)},
    )


if __name__ == "__main__":
    if AUDIT.exists() or CARD.exists():
        raise FileExistsError("Use an empty output directory for a fresh research run")
    market = study.daily["prices"](Path(sys.argv[1]).read_bytes(), study.END + study.DAY)
    rows, card = evaluate(market)
    AUDIT.write_text(json.dumps(rows, separators=(",", ":")) + "\n")
    study.write(CARD, card)

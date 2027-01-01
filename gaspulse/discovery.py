"""Monthly expression search for seven-session direction. See docs/gaspulse-discovery.md."""

import json
import sys
from itertools import combinations
from pathlib import Path

import numpy as np

from . import agent, study
from .extended import DATA, score

WINDOWS = (3, 5, 10, 21, 42, 63)
TRAIN = 504
H = 7
AUDIT = DATA / "discovery.json"
CARD = study.ROOT / "web/data/discovery.json"


def generate(prices):
    if len(prices) < TRAIN + H + max(WINDOWS) or not np.all(np.isfinite(prices) & (prices > 0)):
        raise ValueError("Invalid history")
    changes = np.diff(np.log(prices))
    stats = {}
    for w in WINDOWS:
        x = np.lib.stride_tricks.sliding_window_view(changes, w)
        total = np.abs(x).sum(axis=1)
        features = {
            "Drift": x.mean(axis=1),
            "Volatility": x.std(axis=1),
            "Breadth": (x > 0).mean(axis=1),
            "Efficiency": np.divide(
                x.sum(axis=1), total, out=np.zeros_like(total), where=total > 0
            ),
        }
        for name, v in features.items():
            stats.setdefault(name, {})[w] = np.pad(v, (w, 0), constant_values=np.nan)
    rules = {}
    for name, series in stats.items():
        for short, long in combinations(WINDOWS, 2):
            a, b = series[short], series[long]
            rules[f"{name} {short} above {long}"] = a > b
            rules[f"{name} {short} below {long}"] = a < b
    return rules


def search(rules, prices, i):
    start = i - H - TRAIN + 1
    if start < max(WINDOWS):
        raise ValueError("Not enough settled training calls")
    actual = prices[start + H : i + 1] > prices[start : i - H + 1]
    hits = {k: int(np.sum(v[start : i - H + 1] == actual)) for k, v in rules.items()}
    chosen = {}
    for key in sorted(hits, key=hits.get, reverse=True):
        chosen.setdefault(key.split()[0], key)
        if len(chosen) == 3:
            break
    return {key: hits[key] for key in chosen.values()}


def vote(rules, selection, i):
    votes = {k: bool(rules[k][i]) for k in selection}
    return dict(votes=votes, signal=sum(votes.values()) >= 2)


def evaluate(market):
    prices = np.array(list(market.values()))
    rules = generate(prices)
    reference = json.loads((DATA / "seven.json").read_text())
    prior = json.loads(agent.AUDIT.read_text())
    days = list(map(str, market))
    rows = {}
    searches = {}
    for i, day in enumerate(days):
        if day < "2022-01-01":
            continue
        month = day[:7]
        if month not in searches:
            searches[month] = dict(day=day, selected=search(rules, prices, i))
        if day not in reference:
            continue
        end = days[i + H]
        actual = bool(prices[i + H] > prices[i])
        if any((r[day]["end"], r[day]["actual"]) != (end, actual) for r in (reference, prior)):
            raise ValueError(f"Changed target {day}")
        rows[day] = dict(
            **vote(rules, searches[month]["selected"], i),
            base=prior[day]["votes"]["return21"],
            actual=actual,
            end=end,
        )
    if rows.keys() != reference.keys() or len(rows) != 1051:
        raise ValueError("Unmatched origins")
    card = score(rows, True)
    if card["base"] != 601:
        raise ValueError("Benchmark changed")
    card["passes"] = card["signal"] > 601 and card["gainCI"][0] > 0
    card["years"] = {
        y: score({d: r for d, r in rows.items() if d.startswith(y)})
        for y in sorted({d[:4] for d in rows})
    }
    return dict(searches=searches, rows=rows), card


def lock(report, market, now):
    day = max(market)
    stamp = str(day)
    if now.date() != day + study.DAY or now.hour >= 12 or day < study.END:
        return
    calls = report["calls"]
    entry = calls.get(stamp)
    if not entry or entry["anchor"] != study.daily["fingerprint"](market[day]):
        return
    signals = entry["signals"]
    if "discovery" in signals or "agent" not in signals:
        return
    prices = np.array(list(market.values()))
    rules = generate(prices)
    i = len(prices) - 1
    previous = next(
        (
            c["signals"]["discovery"]
            for d, c in sorted(calls.items())
            if d[:7] == stamp[:7] and d < stamp and "discovery" in c["signals"]
        ),
        None,
    )
    selected = previous["selected"] if previous else search(rules, prices, i)
    signals["discovery"] = dict(
        issued=now.isoformat(),
        searched=previous["searched"] if previous else stamp,
        selected=selected,
        base=signals["agent"]["votes"]["return21"],
        **vote(rules, selected, i),
    )


if __name__ == "__main__":
    if AUDIT.exists() or CARD.exists():
        raise FileExistsError("Existing replay. Use evaluate() for verification.")
    market = study.daily["prices"](Path(sys.argv[1]).read_bytes(), study.END + study.DAY)
    audit, card = evaluate(market)
    AUDIT.write_text(json.dumps(audit, separators=(",", ":")) + "\n")
    study.write(CARD, card)

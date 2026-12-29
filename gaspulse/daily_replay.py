"""Reproduce the confidence replay in docs/gaspulse-daily-replay.md."""

import json
import subprocess
import sys
import time
from datetime import UTC, date, datetime
from pathlib import Path

import numpy as np

from . import accuracy, checkpoint, matched, study

AUDIT = accuracy.DATA / "daily_contracts.json"
CARD = study.ROOT / "web/data/daily_replay.json"


def collect(market, days):
    requests = {}
    for d in sorted(days):
        for offset in [1, 2]:
            requests.setdefault(matched.symbol(d, offset), []).append(d)
    found = {str(d): [] for d in days}
    status = {}
    for name, dates in requests.items():
        start = int(datetime.combine(min(dates), datetime.min.time(), tzinfo=UTC).timestamp())
        stop = int(
            datetime.combine(max(dates) + study.DAY, datetime.min.time(), tzinfo=UTC).timestamp()
        )
        url = (
            f"https://query1.finance.yahoo.com/v8/finance/chart/{name}"
            f"?period1={start}&period2={stop}&interval=1d"
        )
        time.sleep(0.4)
        raw = subprocess.check_output(
            ["curl", "-sSL", "-A", "Mozilla/5.0", "--max-time", "20", "-w", "%{http_code}", url]
        )
        code = int(raw[-3:])
        if code not in (200, 404):
            raise ValueError((name, code))
        status[name] = code
        if code == 404:
            continue
        for d in dates:
            try:
                price = matched.parse(raw[:-3], name, d)
            except ValueError:
                continue
            found[str(d)].append(round(price, 3) == round(market[d], 3))
    return dict(
        status=status, days={d: len(v) == 2 and sum(v) == 1 for d, v in sorted(found.items())}
    )


def score(rows, mask):
    chosen = np.array(mask, dtype=bool)
    hits = chosen & np.array([r["base"] == r["actual"] for r in rows])
    curve = [
        [int(hits[i : i + 252].sum()), int(chosen[i : i + 252].sum())]
        for i in range(len(rows) - 251)
    ]
    return dict(
        hits=int(hits.sum()),
        n=int(chosen.sum()),
        curve=curve,
        ci=accuracy.selective.intervals(hits, chosen)[0] if chosen.any() else None,
    )


def evaluate(audit):
    source = json.loads(accuracy.AUDIT.read_text())
    reference = json.loads(checkpoint.CARD.read_text())["all"]["curve"]
    days = [d for d in sorted(source) if d >= "2022-01-01"]
    rows = [source[d] for d in days]
    for d, r in zip(days, rows, strict=True):
        pred = accuracy.decide(d, r["base"], r["state"], source)
        if pred["estimate"] != r["estimate"]:
            raise ValueError(d)
    exact = [f"{r['estimate'] * 100:.1f}" == "52.1" for r in rows]
    verified = [
        audit["days"][d] and audit["days"][r["end"]] for d, r in zip(days, rows, strict=True)
    ]
    full = score(rows, [True] * len(days))
    if len(reference) != 995 or any(
        [days[i], days[i + 251], rows[i + 251]["end"], point[0]] != ref
        for i, (point, ref) in enumerate(zip(full["curve"], reference, strict=True))
    ):
        raise ValueError("Unexpected windows")
    return dict(
        exact=score(rows, exact),
        lower=score(rows, [e and not r["base"] for e, r in zip(exact, rows, strict=True)]),
        nearby=score(rows, [0.50 <= r["estimate"] < 0.55 for r in rows]),
        all=full,
        verified=score(rows, verified),
        matchedExact=score(rows, [v and e for v, e in zip(verified, exact, strict=True)]),
    )


if __name__ == "__main__":
    if not AUDIT.exists():
        market = study.daily["prices"](Path(sys.argv[1]).read_bytes(), study.END + study.DAY)
        history = json.loads(accuracy.AUDIT.read_text())
        days = {
            date.fromisoformat(v)
            for d, r in history.items()
            if d >= "2022-01-01"
            for v in (d, r["end"])
        }
        study.write(AUDIT, collect(market, days))
    card = evaluate(json.loads(AUDIT.read_text()))
    for k, r in card.items():
        print(k, r["hits"], r["n"], r["ci"], sum(n > 0 for h, n in r["curve"]), r["curve"][-1])
    CARD.write_text(json.dumps(card, separators=(",", ":")) + "\n")

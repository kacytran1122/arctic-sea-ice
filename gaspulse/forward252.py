"""One prospective cohort, registered in docs/gaspulse-forward252.md."""

import hashlib
import json
import math
from datetime import date, datetime, timedelta
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "data/gaspulse/forward252-lock.json"
FIRST = date(2026, 12, 29)
N = 252
MODELS = ("matched", "reverse", "adaptive", "selector")


def verify():
    manifest = json.loads(MANIFEST.read_text())
    if not manifest:
        raise ValueError("Missing trial locks")
    for path, digest in manifest.items():
        if hashlib.sha256((ROOT / path).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Frozen 252-forecast protocol changed: {path}")
    return hashlib.sha256(MANIFEST.read_bytes()).hexdigest()


def final_test(net):
    x = np.asarray(net, dtype=float)
    if x.shape != (N, 4) or not np.isfinite(x).all():
        raise ValueError("Need 252 complete observations")
    rng = np.random.default_rng(29)
    blocks = np.stack([np.roll(x, -i, axis=0)[:21].sum(axis=0) for i in range(N)])
    totals = blocks[rng.integers(N, size=(20000, 12))].sum(axis=1)
    lower = np.quantile(totals, 0.05 / 4, axis=0)
    return dict(lower=lower.tolist(), passed=((x.sum(axis=0) > 0) & (lower > 0)).tolist())


def eligible(report, day, now):
    key = str(day)
    order = report.get("paper", {}).get("orders", {}).get(key)
    calls = [report.get(k, {}).get(key) for k in MODELS]
    if not order or not all(calls) or "sizing" not in order:
        return None
    base = calls[0]
    if (
        not base.get("contract")
        or base.get("suspended")
        or base["progress"]
        or "result" in base
        or "entryDay" in order
    ):
        return None
    stamps = [c["issued"] for c in calls] + [order["queued"], order["sizing"]["locked"]]
    start = now.replace(hour=6, minute=0, second=0, microsecond=0)
    if (
        day < FIRST
        or now.date() != day + timedelta(days=1)
        or now.hour >= 12
        or not all(start <= datetime.fromisoformat(t) <= now for t in stamps)
        or not all(type(c["signal"]) is bool for c in calls)
    ):
        return None
    sides = [1 if c["signal"] else -1 for c in calls]
    size = order["sizing"]["size"]
    if order["sides"] != sides or not 0 < size <= 1:
        raise ValueError("Invalid trial order")
    return dict(
        issued=now.isoformat(),
        sides=sides,
        size=size,
        symbol=order["symbol"],
        target=base["target"],
    )


def settle(row, order, origin, paper, sessions):
    if row["size"] != order["sizing"]["size"] or any(
        row[k] != order[k] for k in ("symbol", "sides")
    ):
        raise ValueError("Frozen order changed")
    row.pop("open", None)
    if "entry" not in order:
        return
    for field in ("entryDay", "entry"):
        if row.setdefault(field, order[field]) != order[field]:
            raise ValueError("Entry changed")
    if (
        not sessions
        or row["entryDay"] != sessions[0]
        or not origin < row["entryDay"]
        or row["entry"] != paper["quotes"][row["symbol"] + "/" + row["entryDay"]]
    ):
        raise ValueError("Unverified entry")
    key = "net" if "net" in order else "open"
    if key not in order["sizing"]:
        return
    end = order["exitDay"] if key == "net" else paper["asOf"]
    mark = paper["quotes"][row["symbol"] + "/" + end]
    if not math.isfinite(mark) or mark <= 0 or mark != order["mark"]:
        raise ValueError("Unverified mark")
    values = [round(row["size"] * (s * (mark - row["entry"]) - 0.12), 8) for s in row["sides"]]
    if not np.allclose(values, order["sizing"][key], rtol=0, atol=1e-7):
        raise ValueError("Net reconciliation failed")
    if key == "net":
        if len(sessions) != 7 or end != sessions[-1] or end <= row["entryDay"]:
            raise ValueError("Invalid exit")
        row.update(exitDay=end, exit=mark)
    row[key] = values


def update(report, market, now, lock):
    trial = report.setdefault("trial252", dict(lock=lock, target=N, members={}, missed=[]))
    rows = trial["members"]
    if trial["lock"] != lock or trial["target"] != N or len(rows) > N:
        raise ValueError("Invalid cohort")
    if "final" in trial:
        return
    if len(rows) < N:
        day = max(market)
        key = str(day)
        if key > max(rows, default="") and key not in trial["missed"]:
            member = eligible(report, day, now)
            if member:
                rows[key] = member
        for d in sorted(market):
            if (
                d >= FIRST
                and str(d) not in rows
                and str(d) not in trial["missed"]
                and (
                    now.date() > d + timedelta(days=1)
                    or (now.date() == d + timedelta(days=1) and now.hour >= 12)
                )
            ):
                trial["missed"].append(str(d))
    book = report.get("paper", {})
    for origin, r in rows.items():
        if "net" not in r:
            sessions = [str(d) for d in sorted(market) if d > date.fromisoformat(origin)][:7]
            settle(r, book["orders"][origin], origin, book, sessions)
    closed = [r["net"] for _, r in sorted(rows.items()) if "net" in r]
    if len(closed) == N:
        trial["final"] = dict(checked=now.isoformat(), **final_test(closed))

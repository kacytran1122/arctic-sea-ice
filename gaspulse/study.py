"""Paired daily TTF comparisons. Run from the repository with uv run python -m gaspulse.study."""

import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime
from pathlib import Path
from runpy import run_path

import numpy as np

from .sources import DAY, KEYS, ROOT, archive, build, remote

daily = run_path(str(ROOT / "scripts/daily_ttf.py"))
START = date(2024, 4, 1)
TEST = date(2025, 7, 1)
END = date(2026, 12, 28)
FEATURES = ROOT / "data/gaspulse/features.json"
LIVE = ROOT / "data/observatory/gaspulse.json"
H = daily["HORIZONS"]
write = daily["write"]


def trade_days(market):
    return {d: v for d, v in sorted(market.items()) if d >= START}


def combined(features):
    common = set.intersection(*(set(features[k]) for k in KEYS))
    return {stamp: [features[k][stamp] for k in KEYS] for stamp in common}


def pair(days, values, series, h, realtime=False, *, width=1, test_start=TEST, strength=False):
    calendar = np.array(
        [
            [
                1,
                np.sin(a),
                np.cos(a),
                np.sin(2 * a),
                np.cos(2 * a),
                *[int(t.weekday() == j) for j in range(7)],
            ]
            for t in days
            for a in [2 * np.pi * t.timetuple().tm_yday / 365.25]
        ]
    )
    z = np.array(
        [series.get(str(t), [np.nan] * width if width > 1 else np.nan) for t in days]
    ).reshape(len(days), width)
    valid = np.flatnonzero(np.isfinite(z).all(axis=1))
    for i in valid:
        if days[i] < test_start or (realtime and i != len(days) - 1):
            continue
        train = valid[valid + h <= i]
        if len(train) < 160:
            continue
        x = z[train]
        center = x.mean(axis=0)
        scale = x.std(axis=0)
        scale[scale == 0] = 1.0
        aug = np.column_stack([calendar[train], (x - center) / scale])
        today = np.append(calendar[i], (z[i] - center) / scale)
        y = np.where(values[train + h] > values[train], 1.0, -1.0)
        gram = aug.T @ aug + np.eye(12 + width)
        gram[0, 0] -= 1
        rhs = aug.T @ y
        calls = [
            bool(today[:k] @ np.linalg.solve(gram[:k, :k], rhs[:k]) > 0) for k in (12, 12 + width)
        ]
        row = dict(base=calls[0], signal=calls[1], n=len(train))
        if strength:
            row["strength"] = abs(float(today @ np.linalg.solve(gram, rhs)))
        if not realtime:
            if i + h >= len(days):
                continue
            row.update(end=str(days[i + h]), actual=bool(values[i + h] > values[i]))
        yield str(days[i]), row


def replay(market, features):
    days = list(market)
    values = np.array(list(market.values()))
    results = {}
    audit = {}
    for k, series in {**features, "all": combined(features)}.items():
        results[k] = {}
        audit[k] = {}
        for h in H:
            rows = dict(pair(days, values, series, h, width=len(KEYS) if k == "all" else 1))
            audit[k][h] = rows
            results[k][h] = dict(
                n=len(rows),
                first=min(rows),
                last=max(rows),
                **{a: sum(r[a] == r["actual"] for r in rows.values()) for a in ("base", "signal")},
            )
    for h, rows in audit["all"].items():
        # Index by settlement date, so the line only moves after a close is known.
        net = seasonal = 0
        points = []
        for row in rows.values():
            net += int(row["signal"] == row["actual"]) - int(row["base"] == row["actual"])
            seasonal += int(row["base"] == row["actual"])
            points.append([row["end"], net, seasonal])
        results["all"][h]["curve"] = points
    return results, audit


def update(report, market, features, now):
    days = list(market)
    prices = np.array(list(market.values()))
    positions = {str(t): i for i, t in enumerate(days)}
    scores = report["scores"]
    report["blocked"] = 0
    report["blockedDates"] = []
    for key, call in report["calls"].items():
        i = positions.get(key)
        settled = scores.setdefault(key, {})
        if len(settled) == len(H):
            continue
        if i is None or daily["fingerprint"](float(prices[i])) != call["anchor"]:
            report["blocked"] += 1
            report["blockedDates"].append(key)
            continue
        for h in H:
            if str(h) not in settled and i + h < len(days):
                settled[str(h)] = dict(
                    actual=bool(prices[i + h] > prices[i]),
                    end=str(days[i + h]),
                    checked=now.isoformat(),
                )
    d = days[-1]
    stamp = str(d)
    report["close"] = stamp
    if now.date() != d + DAY or now.hour >= 12:
        return
    saved = report["calls"].setdefault(
        stamp, dict(anchor=daily["fingerprint"](float(prices[-1])), signals={})
    )
    if saved["anchor"] != daily["fingerprint"](float(prices[-1])):
        return
    for k, series in {**features, "all": combined(features)}.items():
        if k in saved["signals"] or stamp not in series:
            continue
        calls = {
            str(h): r
            for h in H
            for _, r in pair(days, prices, series, h, True, width=len(KEYS) if k == "all" else 1)
        }
        if len(calls) == len(H):
            saved["signals"][k] = dict(issued=now.isoformat(), calls=calls)


def monitor():
    from zipfile import BadZipFile

    from . import (
        accuracy,
        adaptive,
        calibration,
        confidence,
        discovery,
        forward252,
        fundamentals,
        hybrid,
        matched,
        paper,
        regime,
        reverse,
        selective,
        selector,
    )
    from .agent import lock

    now = datetime.now(UTC)
    trial_lock = forward252.verify()
    report = json.loads(LIVE.read_text()) if LIVE.exists() else dict(calls={}, scores={})
    features = json.loads(FEATURES.read_text())
    # A failed attempt must not move the last successful refresh forward.
    if report.get("checked") and report.get("failed") is False:
        report.setdefault("lastSuccess", report["checked"])
    report.update(checked=now.isoformat(), failed=True)
    try:
        history = daily["fetch"](now.date())
        market = trade_days(history)
        d = max(market)

        def collect(k):
            if str(d) in features[k]:
                return
            try:
                raw = {s: {} for s in KEYS}
                raw[k] = remote(k, d)
                features[k].update(build(raw, [d])[k])
            except (
                ValueError,
                TypeError,
                IndexError,
                KeyError,
                OSError,
                subprocess.SubprocessError,
            ) as e:
                print("::warning::GasPulse", k, type(e).__name__)

        with ThreadPoolExecutor(4) as pool:
            list(pool.map(collect, KEYS))
        write(FEATURES, features)
        update(report, market, features, datetime.now(UTC))
        try:
            lock(report, history, datetime.now(UTC))
            discovery.lock(report, history, datetime.now(UTC))
            report.pop("agentFailed", None)
        except (ValueError, KeyError, OSError, IndexError, np.linalg.LinAlgError) as e:
            report["agentFailed"] = True
            print("::warning::Agent unavailable", type(e).__name__)
        try:
            fundamentals.lock(report, history, features["pipe"], datetime.now(UTC))
            if "physical" in report["calls"].get(str(d), {}).get("signals", {}):
                report.pop("physicalFailed", None)
        except (
            ValueError,
            TypeError,
            KeyError,
            OSError,
            BadZipFile,
            IndexError,
            subprocess.SubprocessError,
        ) as e:
            report["physicalFailed"] = True
            print("::warning::Fundamentals unavailable", type(e).__name__)
        try:
            hybrid.lock(report, history, datetime.now(UTC))
            if "hybrid" in report["calls"].get(str(d), {}).get("signals", {}):
                report.pop("hybridFailed", None)
        except (ValueError, KeyError, OSError, IndexError, np.linalg.LinAlgError) as e:
            report["hybridFailed"] = True
            print("::warning::Hybrid forecast unavailable", type(e).__name__)
        try:
            regime.lock(report, history, datetime.now(UTC))
            if "regime" in report["calls"].get(str(d), {}).get("signals", {}):
                report.pop("regimeFailed", None)
        except (ValueError, KeyError, OSError, IndexError) as e:
            report["regimeFailed"] = True
            print("::warning::Regime forecast unavailable", type(e).__name__)
        try:
            confidence.update(report, history, datetime.now(UTC))
            report.pop("confidenceFailed", None)
        except (ValueError, KeyError, OSError, IndexError) as e:
            report["confidenceFailed"] = True
            print("::warning::Conditional forecast unavailable", type(e).__name__)
        try:
            selective.update(report, history, datetime.now(UTC))
            report.pop("selectiveFailed", None)
        except (ValueError, KeyError, OSError, IndexError, np.linalg.LinAlgError) as e:
            report["selectiveFailed"] = True
            print("::warning::Selective forecast unavailable", type(e).__name__)
        try:
            accuracy.update(report, history, datetime.now(UTC))
            report.pop("accuracyFailed", None)
        except (ValueError, KeyError, OSError, IndexError) as e:
            report["accuracyFailed"] = True
            print("::warning::Accuracy filter unavailable", type(e).__name__)
        try:
            calibration.update(report, history, datetime.now(UTC))
            report.pop("calibrationFailed", None)
        except (ValueError, KeyError, OSError, IndexError) as e:
            report["calibrationFailed"] = True
            print("::warning::Calibration unavailable", type(e).__name__)
        try:
            matched.update(report, history, datetime.now(UTC))
            reverse.update(report, history, datetime.now(UTC))
        except (
            ValueError,
            TypeError,
            IndexError,
            KeyError,
            OSError,
            subprocess.SubprocessError,
            np.linalg.LinAlgError,
        ) as e:
            report["matchedFailed"] = True
            print("::warning::Contract match unavailable", type(e).__name__)
        try:
            adaptive.update(report, history, datetime.now(UTC))
            report.pop("adaptiveFailed", None)
        except (ValueError, TypeError, IndexError, KeyError, OSError) as e:
            report["adaptiveFailed"] = True
            print("::warning::Adaptive reversal unavailable", type(e).__name__)
        try:
            selector.update(report, history, datetime.now(UTC))
            report.pop("selectorFailed", None)
        except (ValueError, TypeError, IndexError, KeyError, OSError) as e:
            report["selectorFailed"] = True
            print("::warning::Selector unavailable", type(e).__name__)
        try:
            paper.update(report, history, datetime.now(UTC))
        except (ValueError, TypeError, IndexError, KeyError, OSError) as e:
            report["paperFailed"] = True
            print("::warning::Paper book unavailable", type(e).__name__)
        try:
            forward252.update(report, history, datetime.now(UTC), trial_lock)
        except (ValueError, KeyError, TypeError, IndexError) as e:
            raise RuntimeError("Forward ledger check failed. Preserve the prior record.") from e
        report.update(failed=False, missing=[k for k in KEYS if str(d) not in features[k]])
    except (ValueError, TypeError, IndexError, KeyError, OSError, subprocess.SubprocessError) as e:
        print("::warning::TTF unavailable", type(e).__name__)
    report["checked"] = datetime.now(UTC).isoformat()
    if not report["failed"]:
        report["lastSuccess"] = report["checked"]
    write(LIVE, report)


if __name__ == "__main__":
    if len(sys.argv) == 1:
        monitor()
    else:
        market = trade_days(daily["prices"](Path(sys.argv[1]).read_bytes(), END + DAY))
        if len(sys.argv) > 2:
            raw = archive(Path(sys.argv[2]))
            features = build(raw, market)
            if FEATURES.exists():
                raise ValueError("Refusing to replace the feature ledger")
            write(FEATURES, features)
        else:
            features = json.loads(FEATURES.read_text())
        summary, audit = replay(market, features)
        write(ROOT / "web/data/gaspulse.json", summary)
        (ROOT / "data/gaspulse/replay.json").write_text(
            json.dumps(audit, separators=(",", ":")) + "\n"
        )
        print(summary)

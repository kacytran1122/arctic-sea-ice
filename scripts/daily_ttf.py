"""Paired seasonal and route forecasts. Protocol in docs/daily-ttf.md."""

import hashlib
import json
import math
import subprocess
from datetime import UTC, date, datetime, timedelta
from itertools import product
from pathlib import Path
from runpy import run_path
from tempfile import TemporaryDirectory

import numpy as np

ims = run_path(str(Path(__file__).with_name("daily_ims.py")))
ROOT = ims["ROOT"]
DATA = ROOT / "data/observatory"
LIVE = DATA / "daily-ttf.json"
HORIZONS = (1, 3, 7, 14)
FIRST = date(2017, 10, 23)
END = date(2026, 12, 28)
DAY = timedelta(days=1)


def prices(raw, today):
    result = json.loads(raw)["chart"]["result"][0]
    meta = result["meta"]
    if (meta["symbol"], meta["currency"], meta["exchangeName"], meta["instrumentType"]) != (
        "TTF=F",
        "EUR",
        "NYM",
        "FUTURE",
    ):
        raise ValueError("Wrong contract")
    rows = {}
    for ts, v in zip(result["timestamp"], result["indicators"]["quote"][0]["close"], strict=True):
        d = datetime.fromtimestamp(ts, UTC).date()
        if not FIRST <= d < today or v is None:
            continue
        if d in rows or not math.isfinite(v) or v <= 0:
            raise ValueError(d)
        rows[d] = float(v)
    return dict(sorted(rows.items()))


def inputs(days, ledger):
    features = []
    for d in days:
        a = math.tau * d.timetuple().tm_yday / 365.25
        cover = ims["fraction"](ledger, d)
        features.append(
            None
            if cover is None
            else np.array(
                [
                    1.0,
                    math.sin(a),
                    math.cos(a),
                    math.sin(2 * a),
                    math.cos(2 * a),
                    *[int(d.weekday() == k) for k in range(7)],
                    cover,
                ]
            )
        )
    return features


def predict(days, values, x, h, latest=False):
    # Sufficient statistics for two expanding fits. The label entering at i
    # belongs to i-h, whose target is now known.
    gram = np.eye(13)
    gram[0, 0] = 0
    rhs = np.zeros(13)
    n = 0
    for i, d in enumerate(days):
        if i >= h and (previous := x[i - h]) is not None:
            gram += np.outer(previous, previous)
            rhs += previous * (1 if values[i] > values[i - h] else -1)
            n += 1
        if n < 400 or d.year < 2020 or x[i] is None or (latest and i != len(days) - 1):
            continue

        def up(k, i=i, gram=gram, rhs=rhs):
            return bool(x[i][:k] @ np.linalg.solve(gram[:k, :k], rhs[:k]) > 0)

        yield i, dict(base=up(12), ice=up(13), n=n)


def totals(rows):
    return dict(
        n=len(rows),
        base=sum(r["base"] == r["actual"] for r in rows),
        ice=sum(r["ice"] == r["actual"] for r in rows),
    )


def replay(market, ledger):
    days = list(market)
    values = list(market.values())
    x = inputs(days, ledger)
    results = {}
    records = {}
    for h in HORIZONS:
        rows = []
        for i, r in predict(days, values, x, h):
            if i + h < len(days):
                rows.append(
                    dict(
                        origin=str(days[i]),
                        end=str(days[i + h]),
                        actual=values[i + h] > values[i],
                        **r,
                    )
                )
        years = {
            key: totals([r for r in rows if r["origin"].startswith(key)])
            for key in sorted({r["origin"][:4] for r in rows})
        }
        gains = [v["ice"] - v["base"] for v in years.values()]
        p = sum(
            sum(a * b for a, b in zip(gains, sign, strict=True)) >= sum(gains)
            for sign in product((-1, 1), repeat=len(gains))
        ) / 2 ** len(gains)
        results[str(h)] = dict(**totals(rows), p=p, years=years)
        records[str(h)] = rows
    return results, records


def fingerprint(price):
    return hashlib.sha256(str(price).encode()).hexdigest()


def refresh(report, now, market, ledger):
    days = list(market)
    values = list(market.values())
    calls = report.setdefault("calls", {})
    scores = report.setdefault("scores", {})
    positions = {str(day): i for i, day in enumerate(days)}
    report["blocked"] = 0
    for stamp, call in calls.items():
        done = scores.setdefault(stamp, {})
        if len(done) == len(HORIZONS):
            continue
        i = positions.get(stamp)
        if i is None or fingerprint(values[i]) != call["anchor"]:
            report["blocked"] += 1
            continue
        for h in HORIZONS:
            if str(h) not in done and i + h < len(days):
                done[str(h)] = dict(
                    end=str(days[i + h]), actual=values[i + h] > values[i], checked=now.isoformat()
                )
    d = days[-1]
    report["close"] = str(d)
    if str(d) in calls or now.date() != d + DAY or now.hour >= 12:
        return
    x = inputs(days, ledger)
    if x[-1] is None:
        raise ValueError("Missing eligible chart")
    directions = {}
    for h in HORIZONS:
        _, directions[str(h)] = next(predict(days, values, x, h, True))
    calls[str(d)] = dict(
        issued=now.isoformat(),
        anchor=fingerprint(values[-1]),
        chart=str(d - 7 * DAY),
        directions=directions,
    )


def write(path, data):
    path.write_text(json.dumps(data, indent=1, sort_keys=True, allow_nan=False) + "\n")


def fetch(today):
    end = int(datetime.combine(today, datetime.min.time(), tzinfo=UTC).timestamp())
    url = (
        "https://query1.finance.yahoo.com/v8/finance/chart/TTF=F"
        f"?period1=1508716800&period2={end}&interval=1d"
    )
    raw = subprocess.check_output(
        ["curl", "-A", "Mozilla/5.0", "-fsSL", "--retry", "2", "--max-time", "30", url]
    )
    market = prices(raw, today)
    if not market or min(market) != FIRST or (today - max(market)).days > 5 or len(market) < 2300:
        raise ValueError("Stale or incomplete history")
    return market


def monitor():
    report = json.loads(LIVE.read_text()) if LIVE.exists() else dict(calls={}, scores={})
    now = datetime.now(UTC)
    report.update(checked=now.isoformat(), failed=True)
    try:
        market = fetch(now.date())
        ledger = json.loads(ims["ICE"].read_text())
        with TemporaryDirectory() as tmp:
            cache = Path(tmp)
            for day in list(market)[-10:]:
                chart = day - 7 * DAY
                if str(chart) not in ledger:
                    ledger[str(chart)] = ims["extract"](cache, ims["mask"](cache), chart)
                    ims["save"](ledger)
        refresh(report, datetime.now(UTC), market, ledger)
        report["failed"] = False
    except (
        OSError,
        subprocess.SubprocessError,
        ValueError,
        TypeError,
        IndexError,
        KeyError,
        StopIteration,
    ) as e:
        print("::warning::Daily TTF check unavailable", type(e).__name__, str(e)[:120])
    write(LIVE, report)


if __name__ == "__main__":
    import sys

    if len(sys.argv) == 1:
        monitor()
    else:
        market = prices(Path(sys.argv[1]).read_bytes(), END + DAY)
        ledger = json.loads(ims["ICE"].read_text())
        if (
            min(market) != FIRST
            or max(market) != END
            or any(x is None for x in inputs(list(market), ledger))
        ):
            raise ValueError("Audit missing inputs before scoring")
        summary, records = replay(market, ledger)
        write(ROOT / "web/data/daily-ttf.json", summary)
        (ROOT / "data/daily-ttf-replay.json").write_text(
            json.dumps(records, separators=(",", ":")) + "\n"
        )
        print({h: {k: v for k, v in r.items() if k != "years"} for h, r in summary.items()})

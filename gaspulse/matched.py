"""Separate forward-only series. See docs/gaspulse-matched.md."""

import json
import math
import subprocess
from datetime import UTC, datetime

import numpy as np

from . import accuracy, agent, regime, study


def symbol(day, offset):
    year, month = divmod(day.month - 1 + offset, 12)
    return f"TTF{'FGHJKMNQUVXZ'[month]}{(day.year + year) % 100:02}.NYM"


def lookup(name, day):
    start = int(datetime.combine(day, datetime.min.time(), tzinfo=UTC).timestamp())
    url = (
        f"https://query1.finance.yahoo.com/v8/finance/chart/{name}"
        f"?period1={start}&period2={start + 86400}&interval=1d"
    )
    raw = subprocess.check_output(
        ["curl", "-fsSL", "-A", "Mozilla/5.0", "--max-time", "12", "--retry", "1", url]
    )
    return parse(raw, name, day)


def parse(raw, name, day):
    result = json.loads(raw)["chart"]["result"][0]
    m = result["meta"]
    if (m["symbol"], m["currency"], m["exchangeName"], m["instrumentType"]) != (
        name,
        "EUR",
        "NYM",
        "FUTURE",
    ):
        raise ValueError("Unexpected TTF contract")
    values = [
        v
        for t, v in zip(result["timestamp"], result["indicators"]["quote"][0]["close"], strict=True)
        if datetime.fromtimestamp(t, UTC).date() == day and v is not None
    ]
    if len(values) != 1 or not math.isfinite(values[0]) or values[0] <= 0:
        raise ValueError("Missing daily close")
    return values[0]


def match(day, value):
    names = [symbol(day, i) for i in (1, 2)]
    candidates = [name for name in names if round(lookup(name, day), 3) == round(value, 3)]
    if len(candidates) != 1:
        raise ValueError("No unique delivery month")
    return candidates[0]


def target(day):
    for _ in range(7):
        day += study.DAY
        while day.weekday() >= 5 or (day.month, day.day) in {(1, 1), (12, 25)}:
            day += study.DAY
    return str(day)


def update(report, market, now):
    series = report.setdefault("matched", {})
    days = sorted(market)
    last = days[-1]
    key = str(last)
    report["matchedFailed"] = False
    for stamp, row in series.items():
        if "result" in row:
            continue
        d = datetime.fromisoformat(stamp).date()
        if d not in market or study.daily["fingerprint"](market[d]) != row["anchor"]:
            row["suspended"] = True
            continue
        row.pop("suspended", None)
        following = days[days.index(d) + 1 :][:7]
        row["progress"] = len(following)
        if len(following) == 7:
            end = following[-1]
            try:
                name = match(end, market[end])
            except (
                ValueError,
                IndexError,
                KeyError,
                TypeError,
                OSError,
                subprocess.SubprocessError,
            ):
                report["matchedFailed"] = True
                continue
            row["result"] = dict(
                end=str(end), actual=market[end] > market[d], contract=name, checked=now.isoformat()
            )
    if (
        key in series
        or now.date() != last + study.DAY
        or not 6 <= now.hour < 12
        or last < study.END
    ):
        return
    name = match(last, market[last])
    base = agent.experts(market, True)[key]["votes"]["return21"]
    history = json.loads(accuracy.AUDIT.read_text())
    for day, c in sorted(report["calls"].items()):
        old = c["signals"].get("accuracy")
        result = report["scores"].get(day, {}).get("7")
        if old and result:
            history[day] = dict(**old, actual=result["actual"], end=result["end"])
    state = regime.classify(np.array(list(market.values())))
    estimate = accuracy.decide(key, base, state, history)
    series[key] = dict(
        issued=now.isoformat(),
        anchor=study.daily["fingerprint"](market[last]),
        contract=name,
        signal=base,
        confidence=estimate["estimate"],
        n=estimate["n"],
        hits=estimate["hits"],
        target=target(last),
        progress=0,
    )

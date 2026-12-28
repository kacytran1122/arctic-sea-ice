"""Forward only. See docs/live-gas.md for the frozen comparison."""

import csv
import json
import re
from datetime import UTC, date, datetime, timedelta
from math import isfinite
from statistics import mean

from seaice import paths
from seaice.daily import read_table
from seaice.feeds import ROOT, get
from seaice.outlook import observed, read, write_once

URL = (
    "https://www.bundesnetzagentur.de/DE/Gasversorgung/aktuelle_gasversorgung/"
    "_svg/Gaspreise/Gaspreise.html"
)
DAY = timedelta(days=1)


def parse(html):
    labels = re.search(r"labels:\s*\[([^\]]+)", html)[1]
    days = re.findall(r"\d\d\.\d\d\.\d{4}", labels)
    raw = re.search(r"label:\s*'THE Day Ahead',\s*data:\s*\[([^\]]+)", html)[1]
    quotes = {}
    for label, item in zip(days, raw.split(","), strict=True):
        if item.strip() and item.strip() != "null":
            value = float(item)
            if not isfinite(value):
                raise ValueError("Invalid price")
            quotes[datetime.strptime(label, "%d.%m.%Y").date()] = value
    if not quotes:
        raise ValueError("No THE series")
    return quotes


def shift(d, i):
    try:
        return d.replace(year=d.year - i)
    except ValueError:
        return d.replace(year=d.year - i, day=28)


def window(values, d, start, end):
    return next((k for i in range(start, end) if (k := d + i * DAY) in values), None)


def baseline(q, d):
    return next((k for i in range(1, 8) if (k := d - i * DAY) in q), None)


def normal(rows, today, target):
    values = {r.day: r.open for r in rows if r.final and observed(r) and r.day <= today - 8 * DAY}
    sample = [
        values[d]
        for i in range(1, 21)
        for j in range(-7, 8)
        if (d := shift(target, i) + j * DAY) in values
    ]
    return (1 + sum(sample)) / (2 + len(sample))


def monthly():
    with paths.PRICES.open() as f:
        m = {r["month"]: float(r["gas_europe"]) for r in csv.DictReader(f) if r["gas_europe"]}
    m.update(read(ROOT / "PNGASEUUSDM.json"))
    return m


def month(d):
    return d.isoformat()[:7]


def issue(now, q, m, root, lead=7):
    d = now.date()
    ice = root / "trend" / f"{d}.json"
    if not ice.exists():
        return
    trend = read(ice)
    fc = next((f for f in trend["forecasts"] if f["lead"] == lead), None)
    if not fc:
        return
    target = d + lead * DAY
    if (
        fc["fallback"]
        or fc["target"] != str(target)
        or datetime.fromisoformat(trend["issued"]) > now
    ):
        return
    typical = normal(read_table(paths.DAILY_TABLE), d, target)

    def save(kind, votes, end, **kwargs):
        out = root / "gas" / kind / "issues" / ice.name
        if out.exists():
            return
        vote = mean(votes)
        write_once(
            out,
            dict(
                issued=now.isoformat(),
                input=trend["input"],
                target=end,
                p=fc["p"],
                normal=typical,
                vote=vote,
                calendar=vote > 0,
                ice=vote + fc["p"] - typical > 0,
                **kwargs,
            ),
        )

    start = baseline(q, d)
    votes = []
    for i in range(1, 6):
        a = baseline(q, shift(d, i))
        b = window(q, shift(target, i), 0, 6)
        if a and b:
            votes.append(1 if q[b] > q[a] else -1)
    if start and len(votes) >= 2:
        save("week" if lead == 7 else "day", votes, str(target), start=str(start), price=q[start])
    if lead == 7 and month(d) != month(d + DAY):
        pairs = [(month(shift(d, i)), month(shift(d + DAY, i))) for i in range(1, 6)]
        if all(a in m and b in m for a, b in pairs):
            save(
                "month",
                [1 if m[b] > m[a] else -1 for a, b in pairs],
                month(d + DAY),
                start=month(d),
            )


def track(now, q, m, folder):
    latest = None
    scores = []
    for path in sorted((folder / "issues").glob("*.json")):
        latest = read(path)
        out = folder / "scores" / path.name
        end = latest["target"]
        if not out.exists():
            if folder.name in ("week", "day"):
                hit = window(q, date.fromisoformat(end), 0, 6)
                if not hit:
                    continue
                a, b = latest["price"], q[hit]
                end = str(hit)
            else:
                if month(now.date()) <= end or end not in m or latest["start"] not in m:
                    continue
                a, b = m[latest["start"]], m[end]
            write_once(
                out,
                dict(
                    checked=now.isoformat(),
                    end=end,
                    startPrice=a,
                    endPrice=b,
                    ice=latest["ice"] == (b > a),
                    calendar=latest["calendar"] == (b > a),
                ),
            )
        scores.append(read(out))

    def stats(rows):
        return dict(
            n=len(rows),
            ice=sum(r["ice"] for r in rows),
            calendar=sum(r["calendar"] for r in rows),
            different=sum(r["ice"] != r["calendar"] for r in rows),
        )

    return dict(
        latest=latest,
        score=stats(scores),
        primary=stats([r for r in scores if r["end"][5:7] in ("08", "09", "10")]),
        last=scores[-1] if scores else None,
    )


def main():
    now = datetime.now(UTC)
    report = ROOT / "gas-live.json"
    result = read(report) if report.exists() else {}
    result["checked"] = now.isoformat()
    try:
        quotes = parse(get(URL))
        recent = sorted(k for k in quotes if k <= now.date())[-30:]
        if not recent or (result.get("quotes") and str(recent[-1]) < result["quotes"][-1][0]):
            raise ValueError("Outdated gas feed")
        result.update(quotes=[[str(k), quotes[k]] for k in recent], failed=False)
        q = {k: v for k, v in quotes.items() if k < now.date()}
    except Exception as exc:
        print("::warning::THE unavailable", exc)
        result["failed"] = True
        q = {}
    m = monthly()
    last = max(m)
    result["eu"] = [last, m[last]]
    issue(now, q, m, ROOT)
    issue(now, q, m, ROOT, lead=1)
    for kind in ["day", "week", "month"]:
        result[kind] = track(now, q, m, ROOT / "gas" / kind)
    report.write_text(json.dumps(result, allow_nan=False, indent=1) + "\n")


if __name__ == "__main__":
    main()

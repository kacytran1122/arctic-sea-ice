"""Daily JKM minus TTF research spread. No raw quotes in public files."""

import json
import re
import subprocess
from datetime import UTC, date, datetime, timedelta
from html import unescape
from math import isfinite
from xml.etree import ElementTree

from seaice import paths
from seaice.daily import read_table
from seaice.feeds import ROOT
from seaice.live_gas import normal

BASE = "https://www.oilpriceapi.com/live/"
URLS = {
    "ttf": BASE + "dutch-ttf-gas-price",
    "jkm": BASE + "jkm-lng-price",
    "fx": "https://www.ecb.europa.eu/stats/eurofxref/eurofxref-hist-90d.xml",
}
REPORT = ROOT / "gas-spread.json"
DAY = timedelta(days=1)


def fetch(url):
    return subprocess.check_output(
        ["curl", "-fsSL", "--max-time", "30", "--retry", "1", url], timeout=70
    ).decode()


def quote(html, code):
    def meta(key):
        return re.search(rf'<meta name="{key}" content="([^"]+)"', html)[1]

    currency, symbol, unit = ("EUR", "€", "MWh") if code == "ttf" else ("USD", "$", "MMBtu")
    if meta("currency") != currency or unit not in html:
        raise ValueError(code)
    prices = {}
    for row in re.findall(r"<tr\b[^>]*>(.*?)</tr>", html, re.S):
        text = " ".join(unescape(re.sub("<[^>]*>", " ", row)).split())
        m = re.fullmatch(
            r"([A-Z][a-z]{2} \d{1,2}, \d{4}) " + re.escape(symbol) + r"\s*([\d.]+) .*aggregated",
            text,
        )
        if m:
            d = datetime.strptime(m[1], "%b %d, %Y").date()
            if d in prices or not 0 < float(m[2]) < 10000:
                raise ValueError(code)
            prices[d] = float(m[2])
    last = float(meta("price"))
    stamp = datetime.fromisoformat(meta("last-updated")).astimezone(UTC)
    if not prices or not isfinite(last) or last <= 0:
        raise ValueError(code)
    return prices, dict(value=last, asof=stamp.isoformat())


def fx(text):
    result = {}
    for node in ElementTree.fromstring(text).iter():
        if "time" in node.attrib:
            for child in node:
                if child.get("currency") == "USD":
                    rate = float(child.attrib["rate"])
                    if not 0 < rate < 10:
                        raise ValueError("FX")
                    result[date.fromisoformat(node.attrib["time"])] = rate
    if not result:
        raise ValueError("No ECB rates")
    return result


def paired(ttf, jkm, rates, today):
    return {
        str(d): round(jkm[d] - ttf[d] * rates[d] / 3.412141633, 2)
        for d in sorted(ttf.keys() & jkm.keys() & rates.keys())
        if d < today
    }


def collect(today):
    raw = {}
    quotes = {}
    for k in ["ttf", "jkm"]:
        raw[k], quotes[k] = quote(fetch(URLS[k]), k)
    rates = fx(fetch(URLS["fx"]))
    pairs = paired(raw["ttf"], raw["jkm"], rates, today)
    if not pairs:
        raise ValueError("No common dates")
    return pairs, quotes


def issue(now, series, trend, typical):
    today = now.date()
    target = today + 7 * DAY
    start = max((d for d in series if str(today - 7 * DAY) <= d < str(today)), default=None)
    fc = next((r for r in trend["forecasts"] if r["lead"] == 7), None)
    stamp = datetime.fromisoformat(trend["issued"])
    if (
        not start
        or not fc
        or fc["target"] != str(target)
        or fc["fallback"]
        or stamp > now
        or stamp.date() != today
        or fc["p"] == typical
    ):
        return None
    return dict(
        issued=now.isoformat(),
        base=start,
        target=str(target),
        input=trend["input"],
        p=fc["p"],
        normal=typical,
        higher=fc["p"] < typical,
    )


def settle(today, series, calls):
    for r in calls.values():
        target = date.fromisoformat(r["target"])
        if "end" in r or today < target + 4 * DAY:
            continue
        end = min((d for d in series if str(target) <= d <= str(target + 3 * DAY)), default=None)
        r["end"] = end
        if end:
            change = series[end] - series[r["base"]]
            r.update(
                correct=bool(change and (change > 0) == r["higher"]), up=change > 0, down=change < 0
            )


def refresh(report, now, pairs, quotes):
    series = report.setdefault("series", {})
    calls = report.setdefault("calls", {})
    for d, v in pairs.items():
        series.setdefault(d, v)
    report["asof"] = {k: v["asof"] for k, v in quotes.items()}
    today = now.date()
    path = ROOT / "trend" / f"{today}.json"
    if str(today) not in calls and path.exists():
        row = issue(
            now,
            series,
            json.loads(path.read_text()),
            normal(read_table(paths.DAILY_TABLE), today, today + 7 * DAY),
        )
        if row:
            calls[str(today)] = row
    settle(today, series, calls)


def main():
    now = datetime.now(UTC)
    report = json.loads(REPORT.read_text()) if REPORT.exists() else {"series": {}, "calls": {}}
    report["checked"] = now.isoformat()
    try:
        pairs, quotes = collect(now.date())
    except (
        ValueError,
        KeyError,
        TypeError,
        OSError,
        subprocess.SubprocessError,
        ElementTree.ParseError,
    ) as exc:
        print(
            "::warning::Spread feed unavailable. Previous observations retained.",
            type(exc).__name__,
        )
        report["failed"] = True
    else:
        refresh(report, now, pairs, quotes)
        report["failed"] = False
    REPORT.write_text(json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()

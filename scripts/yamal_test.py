"""Reproduce docs/yamal-test.md using archived directions or local source files."""

import json
import sys
from calendar import monthrange
from datetime import datetime
from fractions import Fraction
from itertools import permutations
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np

from seaice import paths
from seaice.price_links import holm

PUBLIC = paths.SITE_DATA.parent
DIRECTIONS = paths.ROOT / "data/yamal-directions.json"
MONTHS = [f"{y}-{m:02}" for y in range(2019, 2026) for m in (8, 9, 10)]
STOCKS = ("DLNG", "9104.T", "TTE.PA")
ORDERS = np.array(list(permutations(range(7))))


def stock(data):
    chart = data["chart"]["result"][0]
    zone = ZoneInfo(chart["meta"]["exchangeTimezoneName"])
    prices = chart["indicators"]["adjclose"][0]["adjclose"]
    days = {
        datetime.fromtimestamp(t, zone).date().isoformat(): v
        for t, v in zip(chart["timestamp"], prices, strict=True)
        if v is not None
    }
    result = []
    for month in MONTHS:
        values = [days[d] for d in sorted(days) if d.startswith(month)]
        if len(values) < 15:
            return None
        result.append(values[-1] > values[0])
    return result


def change(read):
    return [read(s) > read(s[:5] + f"{int(s[5:]) - 1:02}") for s in MONTHS]


def sources(folder):
    result = {s: stock(json.loads((folder / f"{s}.json").read_text())) for s in STOCKS}
    eu = json.loads((folder / "eu.json").read_text())
    assert eu["id"][-2:] == ["indicators", "time"] and all(n == 1 for n in eu["size"][:-2])

    def value(name, s):
        index = eu["dimension"]["indicators"]["category"]["index"][name]
        t = eu["dimension"]["time"]["category"]["index"][s]
        return Fraction(str(eu["value"][str(index * eu["size"][-1] + t)]))

    def tonnes(s):
        return value("QUANTITY_IN_100KG", s) / 10

    result["unit"] = change(lambda s: value("VALUE_IN_EUROS", s) / tonnes(s))
    result["tonnes"] = change(tonnes)
    calls = {}
    for page in folder.glob("page*.json"):
        for feature in json.loads(page.read_text())["features"]:
            a = feature["attributes"]
            assert a["portname"] == "Sabetta"
            if a["portcalls_tanker"] is not None:
                calls[a["date"]] = a["portcalls_tanker"]

    def daily(s):
        n = monthrange(int(s[:4]), int(s[5:]))[1]
        return Fraction(sum(calls[f"{s}-{d:02}"] for d in range(1, n + 1)), n)

    try:
        result["calls"] = change(daily)
    except KeyError:
        result["calls"] = None
    return result


def score(predictions, directions):
    if directions is None:
        return dict(n=0, p=1.0)
    actual = np.array(directions).reshape(7, 3)
    predicted = np.array(predictions).reshape(7, 3)
    correct = predicted == actual
    hits = int(correct.sum())
    null = (predicted == actual[ORDERS]).sum(axis=(1, 2))
    return dict(
        n=21,
        hits=hits,
        up=int(actual.sum()),
        early=int(correct[:3].sum()),
        late=int(correct[3:].sum()),
        p=float((null >= hits).mean()),
    )


def evaluate(inputs):
    assert inputs["months"] == MONTHS
    ice = json.loads((PUBLIC / "monthly-signal.json").read_text())["ice"]
    lookup = {(r["issue"], r["lead"]): r for r in ice}
    results = []
    for market in (*STOCKS, "unit", "tonnes", "calls"):
        for lead in (1, 3, 7, 14):
            rows = [
                lookup[s[:5] + {"08": "07-31", "09": "08-31", "10": "09-30"}[s[5:]], lead]
                for s in MONTHS
            ]
            for model in ("original", "trend"):
                sign = -1 if market == "tonnes" else 1
                calls = [sign * (r[model] - r["normal"]) >= 0 for r in rows]
                results.append(
                    dict(
                        market=market,
                        model=model,
                        lead=lead,
                        **score(calls, inputs["directions"][market]),
                    )
                )
    for r, adj in zip(results, holm([r["p"] for r in results]), strict=True):
        r["adjusted"] = adj
        r["passes"] = bool(
            r["n"]
            and r["hits"] > max(r["up"], 21 - r["up"])
            and r["early"] >= 5
            and r["late"] >= 7
            and adj < 0.05
        )
    return results


if __name__ == "__main__":
    if len(sys.argv) > 1:
        data = dict(months=MONTHS, directions=sources(Path(sys.argv[1])))
        print(json.dumps(data, indent=1))
    else:
        data = json.loads(DIRECTIONS.read_text())
        output = dict(**data, results=evaluate(data))
        (PUBLIC / "yamal.json").write_text(json.dumps(output, indent=1) + "\n")

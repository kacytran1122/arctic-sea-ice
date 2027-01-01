"""TTF fundamentals study and live forecast. See docs/gaspulse-fundamentals.md."""

import json
import sys
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

from . import agent, study
from .extended import DATA, market, score
from .sources import DAY, KYST, get

STOCK = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/nrg_stk_gasm?stk_flow=STKCL_NAT&unit=MIO_M3&sinceTimePeriod=2018-01&geo=EU27_2020&siec=G3000"
DWD = "https://opendata.dwd.de/climate_environment/CDC/observations_germany/climate/daily/kl/recent/tageswerte_KL_00433_akt.zip"
BOX = "23.592,70.680,23.610,70.688"
INPUTS = DATA / "physical-inputs.json"
AUDIT = DATA / "fundamentals.json"
CARD = study.ROOT / "web/data/fundamentals.json"
KEYS = ("Storage", "Heating", "Pipeline", "LNG")
SWITCH = date(2025, 2, 1)


def stocks(doc):
    if doc["size"][:-1] != [1] * 5:
        raise ValueError("Unexpected Eurostat dimensions")
    return {
        m: doc["value"][str(i)]
        for m, i in doc["dimension"]["time"]["category"]["index"].items()
        if str(i) in doc["value"]
    }


def temps(body):
    with ZipFile(BytesIO(body)) as z:
        (name,) = [
            p
            for p in z.namelist()
            if p.startswith("produkt_klima_tag_") and p.endswith("_00433.txt")
        ]
        header, *lines = z.read(name).decode("latin1").splitlines()
        idx = [k.strip() for k in header.split(";")].index("TMK")
        out = {}
        for line in lines:
            parts = line.split(";")
            t = float(parts[idx])
            if int(parts[0]) == 433 and -60 < t < 60:
                out[date.fromisoformat(parts[1])] = t
        return out


def vessels(doc):
    if not doc["success"] or not doc["data"]:
        raise ValueError("No vessel records")
    arrivals = defaultdict(set)
    registry = defaultdict(set)
    for x in doc["data"]:
        if x["arrivallocationid"] != 2328382:
            raise ValueError("Unexpected port")
        if x["shiptypenor"] == "LNG Tanker" and x["mmsino"]:
            day = date.fromisoformat(x["eta"][:10])
            arrivals[day].add(x["mmsino"])
            registry[day.year].add(x["mmsino"])
    return arrivals, registry


def detections(files, registry):
    positions = {}
    for start, end, doc in files:
        if not doc["success"] or not doc["data"]:
            raise ValueError("AIS unavailable")
        for i in range((end - start).days):
            positions[start + i * DAY] = set()
        for m, t, x, y, *_ in doc["data"]:
            d = date.fromisoformat(t[:10])
            if (
                start <= d < end
                and 23.592 <= x <= 23.610
                and 70.680 <= y <= 70.688
                and m in registry[d.year]
            ):
                positions[d].add(m)
    return {
        d: len(ids - positions[d - DAY] - positions[d - 2 * DAY])
        for d, ids in positions.items()
        if d - DAY in positions and d - 2 * DAY in positions
    }


def inputs(days, pipe, stock, temp, arrivals, ais):
    out = {}
    for d in days:
        year, m = divmod(d.year * 12 + d.month - 4, 12)
        month = f"{year}-{m + 1:02d}"
        window = [d - i * DAY for i in range(3, 10)]
        if (
            str(d) not in pipe
            or month not in stock
            or any(t not in temp for t in window)
            or (d >= SWITCH and any(t not in ais for t in window))
        ):
            continue
        out[str(d)] = dict(
            Storage=stock[month],
            Heating=round(sum(max(0, 18 - temp[t]) for t in window), 2),
            Pipeline=pipe[str(d)],
            LNG=sum(ais[t] if d >= SWITCH else len(arrivals.get(t, ())) for t in window),
        )
    return out


def archive(days, folder):
    temp = temps((folder / "hist.zip").read_bytes()) | temps((folder / "recent.zip").read_bytes())
    stock = stocks(json.loads((folder / "stock").read_text()))
    arr, reg = vessels(json.loads((folder / "arr").read_text()))
    files = []
    for p in sorted(folder.glob("ais????-??-??")):
        start = date.fromisoformat(p.name[3:])
        end = min(start + 28 * DAY, study.END + DAY)
        if start == date(2026, 10, 4):
            end = date(2026, 11, 1)
        if start == date(2026, 11, 30):
            end = date(2026, 12, 27)
        files.append((start, end, json.loads(p.read_text())))
    pipe = (
        json.loads((DATA / "early.json").read_text())["pipe"]
        | json.loads(study.FEATURES.read_text())["pipe"]
    )
    return inputs(days, pipe, stock, temp, arr, detections(files, reg))


def remote(d, pipe):
    start, end = d - 11 * DAY, d - 2 * DAY
    with ThreadPoolExecutor(4) as pool:
        a = pool.submit(get, STOCK)
        b = pool.submit(get, DWD)
        c = pool.submit(
            get,
            KYST + "voyage/arrivals/for-locations",
            dict(locationIds=[2328382], fromYear=start.year, toYear=d.year),
        )
        e = pool.submit(
            get,
            KYST + "ais/positions/within-bbox-time",
            dict(
                bbox=BOX,
                start=start.strftime("%Y%m%d0000"),
                end=end.strftime("%Y%m%d0000"),
                minSpeed=-1,
            ),
        )
        arr, reg = vessels(json.loads(c.result()))
        if not all(reg[y] for y in range(start.year, (end - DAY).year + 1)):
            raise ValueError("Missing LNG carrier register")
        ais = detections([(start, end, json.loads(e.result()))], reg)
        return inputs([d], pipe, stocks(json.loads(a.result())), temps(b.result()), arr, ais)


def generate(features):
    rows = sorted(features)
    return {
        stamp: {
            f"{k} {op} {lag}": (
                features[stamp][k] > features[rows[i - lag]][k]
                if op == "above"
                else features[stamp][k] < features[rows[i - lag]][k]
            )
            for k in KEYS
            for lag in (5, 10, 21)
            for op in ("above", "below")
        }
        for i, stamp in enumerate(rows)
        if i >= 21
    }


def select(rules, settled):
    if len(settled) < 100:
        raise ValueError("Insufficient training history")
    eligible = settled[-100:]
    hits = {k: sum(rules[d][k] == actual for d, actual in eligible) for k in rules[eligible[-1][0]]}
    return {
        k: hits[k]
        for family in KEYS
        for k in [max((r for r in hits if r.startswith(family + " ")), key=hits.get)]
    }


def predict(rules, stamp, selected):
    votes = {k: rules[stamp][k] for k in selected}
    return dict(votes=votes, signal=sum(votes.values()) >= 3)


def training(prices, rules):
    days = list(prices)
    return [
        (str(d), str(end), prices[end] > prices[d])
        for d, end in zip(days[:-7], days[7:], strict=True)
        if str(d) in rules
    ]


def evaluate(prices, features):
    rules = generate(features)
    prior = json.loads(agent.AUDIT.read_text())
    reference = json.loads((DATA / "seven.json").read_text())
    searches = {}
    rows = {}
    complete = training(prices, rules)
    for day, end, actual in complete:
        if day < "2022-01-01":
            continue
        month = day[:7]
        if month not in searches:
            past = [(k, y) for k, e, y in complete if e <= day]
            if len(past) < 100:
                continue
            searches[month] = dict(day=day, selected=select(rules, past))
        if day not in reference:
            continue
        if any((r[day]["end"], r[day]["actual"]) != (end, actual) for r in (reference, prior)):
            raise ValueError("Changed TTF outcome")
        rows[day] = dict(
            **predict(rules, day, searches[month]["selected"]),
            end=end,
            actual=actual,
            base=prior[day]["votes"]["return21"],
        )
    card = score(rows, True)
    card["passes"] = card["signal"] / card["n"] > 0.572 and card["gainCI"][0] > 0
    card["years"] = {
        y: score({d: r for d, r in rows.items() if d.startswith(y)})
        for y in sorted({d[:4] for d in rows})
    }
    card["hits"] = {
        k: sum(
            v == r["actual"]
            for r in rows.values()
            for name, v in r["votes"].items()
            if name.startswith(k + " ")
        )
        for k in KEYS
    }
    return dict(searches=searches, rows=rows), card


def lock(report, prices, pipe, now):
    d = max(prices)
    stamp = str(d)
    entry = report["calls"].get(stamp)
    if not entry or now.date() != d + DAY or now.hour >= 12 or d < study.END:
        return
    signals = entry["signals"]
    if "physical" in signals:
        return
    if "agent" not in signals or entry["anchor"] != study.daily["fingerprint"](prices[d]):
        raise ValueError("No matched benchmark")
    history = json.loads(INPUTS.read_text())
    for key, c in report["calls"].items():
        if key < stamp and "physical" in c["signals"]:
            history[key] = c["signals"]["physical"]["inputs"]
    if stamp not in history:
        history.update(remote(d, pipe))
    if stamp not in history:
        raise ValueError("Missing physical inputs")
    rules = generate(history)
    prior = next(
        (
            c["signals"]["physical"]
            for k, c in sorted(report["calls"].items())
            if k[:7] == stamp[:7] and k < stamp and "physical" in c["signals"]
        ),
        None,
    )
    selected = (
        prior["selected"]
        if prior
        else select(rules, [(k, y) for k, end, y in training(prices, rules) if end <= stamp])
    )
    issued = datetime.now(UTC)
    if issued.date() != d + DAY or issued.hour >= 12:
        raise ValueError("Issue window closed")
    signals["physical"] = dict(
        issued=issued.isoformat(),
        searched=prior["searched"] if prior else stamp,
        selected=selected,
        inputs=history[stamp],
        base=signals["agent"]["votes"]["return21"],
        **predict(rules, stamp, selected),
    )


if __name__ == "__main__":
    if any(p.exists() for p in [INPUTS, AUDIT, CARD]):
        raise FileExistsError("Existing fundamentals replay")
    prices = market(Path(sys.argv[1]))
    observed = archive(prices, Path(sys.argv[2]))
    audit, card = evaluate(prices, observed)
    study.write(INPUTS, observed)
    AUDIT.write_text(json.dumps(audit, separators=(",", ":")) + "\n")
    study.write(CARD, card)

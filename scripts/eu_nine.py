"""Eurostat national reconstruction and paired study per docs/eu-nine.md."""

import sys
from calendar import monthrange
from math import isfinite, prod
from pathlib import Path
from runpy import run_path
from urllib.request import urlopen

study = run_path(str(Path(__file__).with_name("yamal_summers.py")))
read, save = study["read"], study["save"]
ROOT = study["ROOT"]
PANEL = ROOT / "data/eu-rebuilt.json"
PUBLIC = ROOT / "web/public"
MEMBERS = "AT BE BG HR CY CZ DK EE FI FR DE EL HU IE IT LV LT LU MT NL PL PT RO SK SI ES SE".split()
SUPPLIERS = "NO DZ RU AZ LY UK".split()
PRODUCTS = ("G3000", "G3200")
MONTHS = [f"{y}-{m:02}" for y in (2019, 2020) for m in range(5, 9)]
URL = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/nrg_ti_gasm?"


def source(directory, key):
    path = directory / key
    if not path.exists():
        query = (
            "time=" + key[3:] if key.startswith("all") else f"partner={key}&sinceTimePeriod=2018-01"
        )
        with urlopen(URL + query + "&unit=MIO_M3", timeout=60) as r:
            path.write_bytes(r.read())
    data = read(path)

    def value(geo, partner, siec, time):
        keys = dict(geo=geo, partner=partner, siec=siec, time=time, unit="MIO_M3", freq="M")
        i = sum(
            data["dimension"][k]["category"]["index"][keys[k]] * prod(data["size"][j + 1 :])
            for j, k in enumerate(data["id"])
        )
        return data["value"].get(str(i))

    return value, list(data["dimension"]["partner"]["category"]["index"])


def national(value, partner, product, t):
    return sum(value(k, partner, product, t) or 0 for k in MEMBERS)


def extract(directory):
    directory.mkdir(exist_ok=True, parents=True)
    errors = []
    for k in SUPPLIERS:
        lookup, _ = source(directory, k)
        for y in (2018, 2021, 2022, 2023, 2024, 2025, 2026):
            for m in range(5, 9):
                for product in PRODUCTS:
                    t = f"{y}-{m:02}"
                    diff = national(lookup, k, product, t) - lookup("EU27_2020", k, product, t)
                    if abs(diff) > 0.0011:
                        raise ValueError((k, product, t, diff))
                    errors.append(abs(diff))
    print("Published cells checked", len(errors), "maximum difference", max(errors))
    balance = directory / "cb"
    if not balance.exists():
        url = (
            URL.replace("nrg_ti_gasm", "nrg_cb_gasm")
            + "unit=MIO_M3&nrg_bal=IMP&sinceTimePeriod=2019-01&untilTimePeriod=2020-12"
        )
        with urlopen(url, timeout=60) as r:
            balance.write_bytes(r.read())
    cb = read(balance)
    assert (
        cb["id"] == ["freq", "nrg_bal", "siec", "unit", "geo", "time"] and cb["size"][:4] == [1] * 4
    )
    result = {}
    for t in MONTHS:
        lookup, partners = source(directory, "all" + t)
        absent = []
        for country in MEMBERS:
            for product in PRODUCTS:
                total = lookup(country, "TOTAL", product, t)
                if product == "G3000":
                    idx = (
                        cb["dimension"]["geo"]["category"]["index"][country] * cb["size"][-1]
                        + cb["dimension"]["time"]["category"]["index"][t]
                    )
                    verified = cb["value"][str(idx)]
                    if country == "CY" and t.startswith("2019") and verified == 0 and total is None:
                        total = verified
                    if total is None or abs(total - verified) > 0.01:
                        raise ValueError((t, country, total, verified))
                parts = sum(lookup(country, k, product, t) or 0 for k in partners if k != "TOTAL")
                if total is None:
                    if product == "G3000" or parts:
                        raise ValueError((t, country, product))
                    absent.append(country)
                    continue
                expected = -1 if (t, country, product) == ("2019-05", "DE", "G3000") else 0
                if abs(total - parts - expected) > 0.01:
                    raise ValueError((country, product, t, total, parts))
        result[t] = dict(
            noReportedLNG=absent,
            volumes={k: [round(national(lookup, k, p, t), 6) for p in PRODUCTS] for k in SUPPLIERS},
        )
    return result


def rates(panel):
    if set(panel) != set(MONTHS):
        raise ValueError("Missing month")
    result = {}
    for t, record in panel.items():
        pairs = record["volumes"]
        if set(pairs) != set(SUPPLIERS) or not all(
            isfinite(a) and 0 <= b <= a for a, b in pairs.values()
        ):
            raise ValueError(t)
        result[t] = sum(a - b for a, b in pairs.values()) / monthrange(int(t[:4]), int(t[5:]))[1]
    return result


def run():
    panel = read(study["PANEL"])
    rows = study["replay"](panel, rates(read(PANEL)))[1]["rows"]
    prior = read(PUBLIC / "yamal-summers.json")[1]["rows"]
    if [r for r in rows if int(r["month"][:4]) not in (2019, 2020)] != prior:
        raise ValueError("Earlier results changed")
    hits = [sum(r["calls"][i] == r["up"] for r in rows) for i in range(4)]
    diffs = [int(r["calls"][3] == r["up"]) - int(r["calls"][0] == r["up"]) for r in rows]
    return dict(
        rows=rows,
        hits=hits,
        changes=sum(abs(x) for x in diffs),
        wins=diffs.count(1),
        p=study["chance"]([sum(diffs[i : i + 3]) for i in range(0, len(diffs), 3)]),
        rises=sum(r["up"] for r in rows),
        iceChanges=sum(r["calls"][2] != r["calls"][3] for r in rows),
    )


if __name__ == "__main__":
    if len(sys.argv) > 1:
        save(PANEL, extract(Path(sys.argv[1])))
    out = run()
    print({k: v for k, v in out.items() if k != "rows"})
    for r in out["rows"][3:9]:
        print(r["month"], r["up"], r["calls"])
    save(PUBLIC / "eu-nine.json", out)

"""Frozen Yamal and TTF tests, docs/gas-controls.md."""

import json
import sys
from calendar import monthrange
from itertools import product
from math import prod
from pathlib import Path
from runpy import run_path

import numpy as np
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]
lags = run_path(str(ROOT / "scripts/yamal_lags.py"))
study = lags["study"]
eu = study["eu"]
EXTRA = ("stocks", "heating", "cooling", "pipeline")


def reader(path):
    d = json.loads(path.read_text())

    def get(t, **kw):
        fields = dict(freq="M", geo="EU27_2020", unit="MIO_M3", siec="G3000", time=t) | kw
        idx = sum(
            d["dimension"][key]["category"]["index"][fields[key]] * prod(d["size"][i + 1 :])
            for i, key in enumerate(d["id"])
        )
        return d["value"].get(str(idx))

    return get


def extract(folder, monthly):
    stock, weather, gas = [reader(folder / name) for name in ("stock", "nrg_chdd_m", "nrg_ti_gasm")]
    results = {}
    for t in study["MONTHS"][12:-1]:
        s = stock(t, stk_flow="STKCL_NAT")
        missing = []
        rebuilt = s is None
        if rebuilt:
            members = {k: stock(t, geo=k, stk_flow="STKCL_NAT") for k in eu["MEMBERS"]}
            missing = [k for k, v in members.items() if v is None]
            s = sum(v for v in members.values() if v is not None)
        flow = 0
        rebuilt_flow = False
        for partner in eu["SUPPLIERS"]:
            pair = [gas(t, partner=partner, siec=k) for k in eu["PRODUCTS"]]
            if None in pair:
                cell, _ = eu["source"](monthly, "all" + t)
                pair = [eu["national"](cell, partner, k, t) for k in eu["PRODUCTS"]]
                rebuilt_flow = True
            if not pair[0] >= pair[1] >= 0:
                raise ValueError((t, partner))
            flow += pair[0] - pair[1]
        n = monthrange(int(t[:4]), int(t[5:]))[1]
        results[t] = dict(
            stocks=round(s, 6),
            stockRebuilt=rebuilt,
            missingStocks=missing,
            heating=weather(t, unit="NR", indic_nrg="HDD"),
            cooling=weather(t, unit="NR", indic_nrg="CDD"),
            pipeline=round(flow / n, 8),
            pipelineRebuilt=rebuilt_flow,
        )
        if not all(np.isfinite(results[t][k]) for k in EXTRA) or s <= 0 or flow <= 0:
            raise ValueError(t)
    return results


def replay(rows):
    x = np.array(
        [
            [r[k] for k in ("price", "total", "asia", *EXTRA)]
            + [r["month"][:4] == "2022"]
            + [int(r["month"][5:]) == i for i in range(1, 13)]
            + [r["iceSignal"]]
            for r in rows
        ],
        float,
    )
    y = np.array([r["ttf"] for r in rows])
    calls = []
    errors = [[], []]
    for i, r in enumerate(rows):
        if r["target"] < "2023-01":
            continue
        call = dict(month=r["target"], up=bool(y[i] > 0))
        for j, key in enumerate(("base", "ice")):
            features = x if j else x[:, :-1]
            model = make_pipeline(StandardScaler(), Ridge(alpha=1))
            pred = model.fit(features[:i], y[:i]).predict(features[i : i + 1])[0]
            call[key] = bool(pred > 0)
            errors[j].append(abs(pred - y[i]))
        calls.append(call)

    def diff(r):
        return int(r["ice"] == r["up"]) - int(r["base"] == r["up"])

    gains = [
        sum(diff(r) for r in calls if r["month"].startswith(str(y))) for y in range(2023, 2026)
    ]
    p = sum(np.dot(sign, gains) >= sum(gains) for sign in product([-1, 1], repeat=3)) / 8
    return dict(
        calls=calls, gains=gains, p=float(p), mae=[round(float(np.mean(a)), 4) for a in errors]
    )


def run(panel, controls, signals):
    rows = lags["paired"](panel, 1, False)
    for i, r in enumerate(rows, 12):
        target = panel[i + 1]["month"]
        r.update(
            controls[r["month"]], target=target, price=panel[i]["ttf"], iceSignal=signals[target]
        )
    clean = [r for r in rows if "2022" not in (r["month"][:4], r["target"][:4])]

    def slopes(records):
        return dict(
            n=len(records),
            **{
                key: study["fit"](records, "asia", key, 1, extra=EXTRA, comparisons=4)
                for key in ("imports", "ttf")
            },
        )

    return dict(full=slopes(rows), outside=slopes(clean), forecast=replay(rows))


if __name__ == "__main__":
    monthly, ships, folder = map(Path, sys.argv[1:])
    data = ROOT / "web/data"
    panel = study["inputs"](monthly, ships)
    if lags["run"](panel) != json.loads((data / "yamal-lags.json").read_text()):
        raise ValueError("Original lag results changed")
    controls = extract(folder, monthly)
    signals = json.loads((ROOT / "data/gas-ice.json").read_text())
    report = run(panel, controls, signals)
    for path, value in [
        (ROOT / "data/gas-controls.json", controls),
        (data / "gas-controls.json", report),
    ]:
        path.write_text(json.dumps(value, indent=1, allow_nan=False) + "\n")
    f = report["forecast"]
    print(report["full"], report["outside"], f["gains"], f["p"], f["mae"])
    print([sum(c[k] == c["up"] for c in f["calls"]) for k in ("base", "ice")])

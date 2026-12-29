"""Replay seven sessions from a TTF=F chart and optional early and original archives."""

import json
import math
import sys
from collections import defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path

import numpy as np

from . import sources, study
from .sources import DAY, KEYS, ROOT

DATA = study.FEATURES.parent
EARLY = DATA / "early.json"


def speed(folder, d, h):
    import eccodes as ec

    f = folder / Path(f"wind/{d}-{h}")
    with f.open("rb") as raw:
        z = []
        for k in ("100u", "100v"):
            g = ec.codes_grib_new_from_file(raw)
            assert (
                ec.codes_get(g, "shortName") in (k, k[-1])
                and ec.codes_get(g, "level") == 100
                and ec.codes_get(g, "forecastTime") == h
                and ec.codes_get(g, "dataDate") == int(d.strftime("%Y%m%d"))
                and ec.codes_get(g, "dataTime") == 1200
            )
            v = ec.codes_grib_find_nearest(g, 54, 8)[0]
            assert v["lat"] == 54 and v["lon"] == 8
            z.append(v["value"])
            ec.codes_release(g)
        return math.hypot(*z) * 3.6


def anchorages(files):
    events = defaultdict(set)
    for path in files:
        doc = json.loads(path.read_text())
        if not doc["success"] or not doc["data"]:
            raise ValueError(path)
        for r in doc["data"]:
            if (
                int(r["dok_id"]) not in (7010, 7011, 7012)
                or r["shiptypelevel5"] != "LNG Tanker"
                or not r["end_time"]
            ):
                continue
            end = datetime.fromisoformat(r["end_time"])
            if end - datetime.fromisoformat(r["start_time"]) >= timedelta(minutes=30):
                events[str(end.date())].add(r["mmsi"])
    d = date(2020, 12, 1)
    out = {}
    while d < date(2024, 3, 1):
        out[str(d)] = len(events[str(d)])
        d += DAY
    return out


def extract(days, old, new):
    raw = {k: {} for k in KEYS}
    for folder in (old, new):
        for letter, key in [("g", "light"), ("f", "heat")]:
            for p in folder.glob(letter + "????-??-??.png"):
                if p.stem[1:] < "2024-04-01":
                    raw[key][p.stem[1:]] = sources.contrast(key, p.read_bytes())
    for y in range(2021, 2025):
        raw["pipe"].update(
            sources.flows(json.loads(((old if y < 2024 else new) / f"p{y}").read_text()))
        )
    raw["lng"] = anchorages([old / f"a{y}" for y in range(2020, 2024)] + [new / "a2024"])
    ais = sources.ships(
        (r for p in new.glob("b2024-??-??") for r in json.loads(p.read_text())), new
    )
    raw["lng"].update({k: v for k, v in ais.items() if k >= "2024-03-01"})
    for d in days:
        try:
            raw["wind"][str(d)] = round(speed(old, d - DAY, 48) - speed(old, d - 2 * DAY, 72), 6)
        except FileNotFoundError:
            continue
    return sources.build(raw, days)


def market(path):
    prices = study.daily["prices"](path.read_bytes(), study.END + DAY)
    return {d: v for d, v in sorted(prices.items()) if d.year >= 2021}


def score(rows, intervals=False):
    a = np.array(
        [
            [r["signal"] == r["actual"], r["base"] == r["actual"], r["actual"]]
            for r in rows.values()
        ],
        dtype=int,
    )
    n = len(a)
    if not n:
        raise ValueError("No paired forecasts")
    result = dict(
        n=n,
        start=min(rows),
        last=max(rows),
        signal=int(a[:, 0].sum()),
        base=int(a[:, 1].sum()),
        up=int(a[:, 2].sum()),
    )
    if intervals:
        rng = np.random.default_rng(20261229)
        obs = np.column_stack([a[:, 0], a[:, 0] - a[:, 1]])
        samples = []
        for _ in range(100):
            starts = rng.integers(n, size=(100, math.ceil(n / 21)))
            idx = ((starts[:, :, None] + np.arange(21)) % n).reshape(100, -1)[:, :n]
            samples.append(obs[idx].mean(axis=1) * 100)
        result["hitCI"], result["gainCI"] = (
            np.percentile(np.concatenate(samples), [2.5, 97.5], axis=0).T.round(4).tolist()
        )
    return result


def report(rows, original):
    early = {k: r for k, r in rows.items() if r["end"] < min(original)}
    years = {
        y: score({k: r for k, r in rows.items() if k.startswith(y)})
        for y in sorted({k[:4] for k in rows})
    }
    return dict(
        years=years,
        full=score(rows, True),
        early=score(early, True),
        original=score(original, True),
    )


def main(price, *folders):
    prices = market(price)
    days = list(prices)
    if folders:
        study.write(EARLY, extract([d for d in days if d < study.START], *folders))
    early = json.loads(EARLY.read_text())
    newer = json.loads(study.FEATURES.read_text())
    features = {k: early[k] | newer[k] for k in KEYS}
    rows = dict(
        study.pair(
            days,
            np.array(list(prices.values())),
            study.combined(features),
            7,
            width=5,
            test_start=date(2022, 1, 1),
        )
    )
    original = json.loads((DATA / "replay.json").read_text())["all"]["7"]
    summary = report(rows, original)
    study.write(DATA / "seven.json", rows)
    study.write(ROOT / "web/data/seven.json", summary)


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))

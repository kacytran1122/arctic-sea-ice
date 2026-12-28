"""Run once as registered in docs/ice-trend-test.md. No writes to live archives."""

import json
from dataclasses import asdict
from datetime import date, timedelta

import numpy as np
from daily_backtest import END, FIRST, OUTPUT, Counts
from sklearn.ensemble import ExtraTreesClassifier

from seaice import paths
from seaice.daily import read_table
from seaice.outlook import LEADS, estimate, observed

SEED = 20261228
DEST = OUTPUT.with_name("ice-trend.json")


def features(valid, day, target):
    past = [valid.get(day - timedelta(days=i)) for i in range(15)]
    if None in past:
        return None
    x = [target.timetuple().tm_yday, day.year, int(past[0].open)]
    x.extend(sum(r.open for r in past[:n]) / n for n in (3, 7, 14))
    for sea in ("kara", "laptev", "east_siberian", "chukchi"):
        level = getattr(past[0], sea)
        x.append(level)
        x.extend(level - getattr(past[n], sea) for n in (3, 7, 14))
    return x


def training(year, examples):
    start = date(year - 20, 1, 1)
    stop = date(year, 1, 1) - timedelta(days=8)
    return [t for t, x in examples.items() if start <= t <= stop and x is not None]


def predict(valid, examples, lead, year):
    train = training(year, examples)
    model = ExtraTreesClassifier(
        n_estimators=128, min_samples_leaf=5, max_features=0.8, random_state=SEED
    )
    model.fit([examples[t] for t in train], [valid[t].open for t in train])
    targets = [
        t
        for t, x in examples.items()
        if FIRST <= t < END and (t - timedelta(days=lead)).year == year and x is not None
    ]
    if not targets:
        return {}
    probs = model.predict_proba([examples[t] for t in targets]) @ model.classes_.astype(float)
    return {t: float(0.75 * p + 0.25 * examples[t][2]) for t, p in zip(targets, probs, strict=True)}


def replay(rows, current):
    valid = {r.day: r for r in rows if observed(r) and r.final}
    result = {str(y): {"year": {}, "season": {}} for y in range(FIRST.year, END.year)}
    fallbacks = 0
    for lead in LEADS:
        gap = timedelta(days=lead + 2)
        examples = {t: features(valid, t - gap, t) for t in sorted(valid) if t < END}
        predictions = {}
        for year in range(FIRST.year - 1, END.year):
            predictions.update(predict(valid, examples, lead, year))
        for i in range((END - FIRST).days):
            target = FIRST + timedelta(days=i)
            latest = valid[target - gap]
            p = predictions.get(target)
            if p is None:
                issued = target - timedelta(days=lead)
                history = {d: r.open for d, r in valid.items() if d <= issued - timedelta(days=8)}
                p = estimate(history, latest, issued, lead)["p"]
                fallbacks += 1
            yr = result[str(target.year)]
            for group in ["year", "season"] if 6 <= target.month <= 11 else ["year"]:
                c = yr[group].setdefault(str(lead), Counts())
                c.days += 1
                c.add(p, valid[target].open, latest.open)
        print("Scored lead", lead, flush=True)
    for y, groups in result.items():
        for group, leads in groups.items():
            for h, c in leads.items():
                old = current[y][group][h]
                if (c.days, c.n, c.opens, c.repeatErrors) != (
                    old["days"],
                    old["n"],
                    old["opens"],
                    old["repeatErrors"],
                ):
                    raise ValueError(f"Unmatched targets: {y} {group} {h}")
    return json.loads(json.dumps(result, default=asdict)), fallbacks


def intervals(current, new):
    years = sorted(current)
    draws = np.random.default_rng(SEED).integers(0, len(years), size=(20000, len(years)))
    ranges = {}
    for lead in map(str, LEADS):
        a = [current[y]["season"][lead] for y in years]
        b = [new[y]["season"][lead] for y in years]
        diff = np.array([v["hits"] - u["hits"] for u, v in zip(a, b, strict=True)])
        opens = np.array([u["opens"] for u in a])[draws].sum(axis=1)
        mask = opens > 0
        changes = diff[draws].sum(axis=1)[mask] / opens[mask]
        ranges[lead] = np.percentile(changes, [2.5, 97.5]).tolist()
    return ranges


if __name__ == "__main__":
    old = json.loads(OUTPUT.read_text())
    new, fallbacks = replay(read_table(paths.DAILY_TABLE), old)
    ranges = intervals(old, new)
    DEST.write_text(
        json.dumps(dict(years=new, ranges=ranges, fallbacks=fallbacks), indent=1, allow_nan=False)
        + "\n"
    )
    print("Fallbacks", fallbacks, "ranges", ranges)
    for period in ("season", "year"):
        for h in map(str, LEADS):
            for data in (old, new):
                group = [v[period][h] for v in data.values()]
                c = {k: sum(r[k] for r in group) for k in group[0]}
                print(
                    period,
                    h,
                    c["hits"],
                    c["falseOpens"],
                    c["hits"] / c["opens"],
                    1 - (c["opens"] - c["hits"] + c["falseOpens"]) / c["n"],
                    c["squaredError"] / c["n"],
                )

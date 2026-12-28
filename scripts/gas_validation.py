"""Reproduce the locked European gas extension in docs/gas-validation.md."""

import json
from datetime import date, timedelta
from runpy import run_path

import numpy as np

from seaice import paths
from seaice.daily import read_table
from seaice.ice_trend import features, probabilities
from seaice.outlook import observed
from seaice.prices import read_prices

PUBLIC = paths.SITE_DATA.parent
SCRIPTS = paths.ROOT / "scripts"
monthly = run_path(str(SCRIPTS / "monthly_signal.py"))
blend = run_path(str(SCRIPTS / "combined.py"))["blend"]
YEARS = range(1999, 2027)
MONTHS = (8, 9, 10)


def forecasts():
    valid = {r.day: r for r in read_table(paths.DAILY_TABLE) if observed(r) and r.final}
    examples = {
        t: features(valid, t - timedelta(days=9), t) for t in sorted(valid) if t.year <= 2026
    }
    archive = json.loads((PUBLIC / "monthly-signal.json").read_text())["ice"]
    old = {r["issue"]: r for r in archive if r["lead"] == 7}
    records = []
    for year in YEARS:
        issues = [date(year, m, 1) - timedelta(days=1) for m in MONTHS]
        targets = [d + timedelta(days=7) for d in issues]
        if any(examples.get(t) is None for t in targets):
            raise ValueError(f"Missing ice in {year}")
        probs = probabilities(valid, examples, year, targets)
        for issued, target in zip(issues, targets, strict=True):
            hist = {t: r.open for t, r in valid.items() if t <= issued - timedelta(days=8)}
            normal = monthly["normal"](hist, issued, target)
            row = dict(issue=str(issued), target=str(target), trend=probs[target], normal=normal)
            if 2010 <= year <= 2025:
                prior = old[str(issued)]
                if prior["target"] != str(target) or any(
                    abs(prior[k] - row[k]) > 1e-10 for k in ("normal", "trend")
                ):
                    raise ValueError(f"Forecast mismatch {issued}")
            records.append(row)
    return records


def summary(rows):
    a = np.array([r["actual"] for r in rows])
    b = np.array([r["calendar"] for r in rows]) == a
    h = np.array([r["prediction"] for r in rows]) == a
    return dict(
        n=len(rows),
        hits=int(h.sum()),
        calendar=int(b.sum()),
        wins=int((h & ~b).sum()),
        losses=int((~h & b).sum()),
    )


def checks(rows):
    def array(key):
        return np.array([r[key] for r in rows]).reshape(-1, 3)

    c = array("score")
    ice = array("trend") - array("normal")
    actual = array("actual")
    correct = blend(c, ice) == actual
    diff = correct.astype(int) - ((c > 0) == actual).astype(int)
    n = len(c)
    order = np.random.default_rng(20261228).random((100000, n)).argsort(axis=1)
    null = (blend(c, ice[order]) == actual).sum(axis=(1, 2))
    p = (1 + int((null >= correct.sum()).sum())) / 100001
    sample = np.random.default_rng(20261229).integers(n, size=(100000, n))
    interval = np.percentile(diff.mean(axis=1)[sample].mean(axis=1) * 100, [2.5, 97.5]).tolist()
    return dict(
        p=p, interval=interval, replicated=bool(diff.sum() > 0 and p < 0.05 and interval[0] > 0)
    )


def evaluate(rows):
    prices = read_prices(paths.PRICES)

    def up(y, m):
        return monthly["up"](prices, "gas_europe", y, m)

    for r in rows:
        y, m = map(int, r["target"][:7].split("-"))
        score = (2 * sum(up(k, m) for k in range(y - 5, y)) - 5) / 5
        r.update(
            actual=up(y, m),
            score=score,
            calendar=score > 0,
            prediction=bool(blend(score, r["trend"] - r["normal"])),
        )
    earlier = rows[:57]
    selected = summary(rows[57:81])
    if (len(rows), selected["hits"], selected["calendar"]) != (84, 17, 11):
        raise ValueError("Selected score mismatch")
    return dict(
        earlier=summary(earlier),
        selected=selected,
        latest=summary(rows[81:]),
        added=summary(earlier + rows[81:]),
        all=summary(rows),
        checks=checks(earlier),
        rows=rows,
    )


if __name__ == "__main__":
    report = evaluate(forecasts())
    (PUBLIC / "gas-validation.json").write_text(json.dumps(report, indent=1) + "\n")
    print({k: v for k, v in report.items() if k != "rows"})

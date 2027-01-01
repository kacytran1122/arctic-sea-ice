"""Daily observatory. Frozen rules in docs/short-range.md."""

import json
from datetime import UTC, date, datetime, timedelta

from seaice import paths
from seaice.daily import read_table
from seaice.feeds import PORTS, ROOT

LEADS = (1, 3, 7, 14)


def estimate(history, latest, issued, lead):
    target = issued + timedelta(days=lead)
    gap = target - latest.day
    pairs = []
    for year in range(issued.year - 20, issued.year):
        try:
            pivot = target.replace(year=year)
        except ValueError:
            pivot = target.replace(year=year, day=28)
        for shift in range(-7, 8):
            d = pivot + timedelta(days=shift)
            if d.year < issued.year and d in history and d - gap in history:
                pairs.append((history[d - gap], history[d]))
    matched = [b for a, b in pairs if a == latest.open]
    used = matched if len(matched) >= 20 else [b for _, b in pairs]
    if len(used) < 20:
        raise ValueError("Too few observations for a daily issue")
    return dict(
        lead=lead,
        target=str(target),
        n=len(used),
        matched=len(matched) >= 20,
        p=(1 + sum(used)) / (2 + len(used)),
    )


def write_once(path, record):
    path.parent.mkdir(exist_ok=True, parents=True)
    with path.open("x") as out:
        json.dump(record, out, indent=1)
        out.write("\n")


def read(path):
    return json.loads(path.read_text())


def observed(row):
    return None not in (row.kara, row.laptev, row.east_siberian, row.chukchi)


def update(rows, now, root=ROOT):
    today = now.date()
    history = {r.day: r.open for r in rows if r.day < today and r.final and observed(r)}
    # Save outcomes separately, including when a new issue must be withheld.
    for issue in sorted((root / "issues").glob("*.json")):
        record = read(issue)
        for f in record["forecasts"]:
            path = root / "scores" / f"{issue.stem}-{f['lead']}.json"
            d = date.fromisoformat(f["target"])
            if d in history and not path.exists():
                actual = history[d]
                write_once(
                    path,
                    dict(
                        target=str(d),
                        actual=actual,
                        scored=now.isoformat(),
                        error=(f["p"] - actual) ** 2,
                        baseline=int(record["open"] != actual),
                    ),
                )
    path = root / "issues" / f"{today}.json"
    if path.exists():
        return
    latest = next((r for r in reversed(rows) if r.day < today), None)
    if not latest or not observed(latest) or (today - latest.day).days > 5:
        print("::warning::Withheld daily issue because ice inputs are stale or missing")
        return
    forecasts = [estimate(history, latest, today, h) for h in LEADS]
    write_once(
        path,
        dict(issued=now.isoformat(), input=str(latest.day), open=latest.open, forecasts=forecasts),
    )


def dashboard(rows, root=ROOT):
    issues = []
    for path in sorted((root / "issues").glob("*.json")):
        issue = read(path)
        trend_path = root / "trend" / path.name
        if trend_path.exists():
            trend = read(trend_path)
            if (
                trend["input"] != issue["input"]
                or trend["open"] != issue["open"]
                or trend["issued"][:10] != issue["issued"][:10]
            ):
                raise ValueError("Forecast inputs do not match")
            issue["trendIssued"] = trend["issued"]
            for f, other in zip(issue["forecasts"], trend["forecasts"], strict=True):
                if (f["lead"], f["target"]) != (other["lead"], other["target"]):
                    raise ValueError("Forecast targets do not match")
                f["trend"] = other["p"]
                f["fallback"] = other["fallback"]
        for f in issue["forecasts"]:
            score = root / "scores" / f"{path.stem}-{f['lead']}.json"
            if score.exists():
                f["score"] = read(score)
                if f["score"]["target"] != f["target"]:
                    raise ValueError("Score target mismatch")
                if "trend" in f:
                    f["score"]["trendError"] = (f["trend"] - f["score"]["actual"]) ** 2
        issues.append(issue)
    ice = [
        dict(
            day=str(r.day),
            open=r.open if observed(r) else None,
            final=r.final,
            seas=[r.kara, r.laptev, r.east_siberian, r.chukchi],
        )
        for r in rows[-800:]
    ]
    # The independent paper ledger is published only at /data/gaspulse.json.
    feeds = {p.stem: read(p) for p in sorted(root.glob("*.json")) if p.stem != "gaspulse"}
    return dict(ice=ice, issues=issues, ports=PORTS, feeds=feeds)


if __name__ == "__main__":
    update(read_table(paths.DAILY_TABLE), datetime.now(UTC))

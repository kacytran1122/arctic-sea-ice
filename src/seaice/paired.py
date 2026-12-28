"""Save one same-day ice-trend prediction alongside each original issue."""

from datetime import UTC, date, datetime, timedelta

from seaice import paths
from seaice.daily import read_table
from seaice.feeds import ROOT
from seaice.ice_trend import features, probabilities
from seaice.outlook import LEADS, observed, read, write_once


def issue_trend(rows, now, root=ROOT):
    today = now.date()
    path = root / "trend" / f"{today}.json"
    original = root / "issues" / path.name
    if path.exists() or not original.exists():
        return
    issue = read(original)
    day = date.fromisoformat(issue["input"])
    available = {r.day: r for r in rows if r.day <= day and observed(r)}
    if (
        not 1 <= (today - day).days <= 5
        or day not in available
        or available[day].open != issue["open"]
        or issue["issued"][:10] != str(today)
    ):
        raise ValueError("Input state does not match original issue")
    valid = {d: r for d, r in available.items() if r.final}
    forecasts = []
    for lead, f in zip(LEADS, issue["forecasts"], strict=True):
        target = today + timedelta(days=lead)
        if f["target"] != str(target) or f["lead"] != lead:
            raise ValueError("Original target mismatch")
        x = features(available, day, target)
        p = f["p"]
        if x is not None:
            gap = target - day
            examples = {
                t: features(valid, t - gap, t)
                for t in sorted(valid)
                if today.year - 20 <= t.year < today.year
            }
            examples[target] = x
            p = probabilities(valid, examples, today.year, [target])[target]
        forecasts.append(dict(lead=lead, target=str(target), p=p, fallback=x is None))
    write_once(
        path, dict(issued=now.isoformat(), input=str(day), open=issue["open"], forecasts=forecasts)
    )
    print("Saved paired forecasts for", today)


if __name__ == "__main__":
    issue_trend(read_table(paths.DAILY_TABLE), datetime.now(UTC))

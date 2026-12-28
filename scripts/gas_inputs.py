"""Build monthly as-of ice anomalies for the paired gas test."""

import json
from datetime import date, timedelta
from runpy import run_path

from seaice import paths
from seaice.daily import read_table
from seaice.ice_trend import features, probabilities
from seaice.outlook import observed

PUBLIC = paths.SITE_DATA.parent


def anomalies():
    normal = run_path(str(paths.ROOT / "scripts/monthly_signal.py"))["normal"]
    valid = {r.day: r for r in read_table(paths.DAILY_TABLE) if observed(r) and r.final}
    examples = {
        t: features(valid, t - timedelta(days=9), t) for t in sorted(valid) if t.year <= 2026
    }
    result = {}
    for year in range(1999, 2027):
        targets = [
            date(year + (m == 13), m if m <= 12 else 1, 7)
            for m in range(2, 14 if year < 2026 else 11)
        ]
        if any(examples.get(t) is None for t in targets):
            raise ValueError("Incomplete inputs")
        probs = probabilities(valid, examples, year, targets)
        for target in targets:
            issue = target - timedelta(days=7)
            cutoff = issue - timedelta(days=8)
            hist = {t: r.open for t, r in valid.items() if t <= cutoff}
            result[str(target)[:7]] = probs[target] - normal(hist, issue, target)
    old = json.loads((PUBLIC / "gas-validation.json").read_text())["rows"]
    if len(old) != 84 or any(
        abs(result[r["target"][:7]] - (r["trend"] - r["normal"])) > 1e-10 for r in old
    ):
        raise ValueError("Archive mismatch")
    return result


if __name__ == "__main__":
    print(json.dumps(anomalies(), indent=1))

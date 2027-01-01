"""Read-only comparison of the live page with committed observations and forecasts."""

import json
import time
from datetime import UTC, date, datetime
from pathlib import Path
from urllib.request import Request, urlopen

from seaice import outlook, paths
from seaice.daily import DayRow, read_table
from seaice.forecast import ISSUE_DATES
from seaice.ledger import FIRST_FORECAST_YEAR, load_all
from seaice.publish import opening_json, score
from seaice.season import all_seasons, season

URL = "https://arctic-sea-ice.career-kitchen.workers.dev"
PLANS = paths.ROOT / "data" / "planning"


def record_plan(today: date, rows: list[DayRow], folder: Path) -> None:
    if not (2027 <= today.year <= 2036 and (today.month, today.day) == (6, 1)):
        return
    path = folder / f"{today.year}.json"
    if not path.exists():
        estimate = opening_json(all_seasons(rows), today.year)["day"]
        with path.open("x") as out:
            json.dump({"issued": today.isoformat(), "opening": estimate}, out)
            out.write("\n")
    print("Transit planning record:", path.read_text())


def verify(today, rows, site, maps, saved, plans, max_age):
    latest = rows[-1]
    if not 0 <= (today - latest.day).days <= max_age or latest.kara is None:
        raise ValueError(f"Check satellite feed: latest row {latest.day}, limit {max_age} days")
    if (
        site["dataThrough"] != latest.day.isoformat()
        or maps["latest"]["day"] != site["dataThrough"]
    ):
        raise ValueError(
            f"Arctic dates out of sync: csv={latest.day}, site={site['dataThrough']}, "
            f"map={maps['latest']['day']}"
        )
    year = today.year
    if latest.day >= date(year, 6, 1):
        observed = season(rows, year)
        live = next(s for s in site["seasons"] if s["year"] == year)
        if live["openDays"] != observed.open_days:
            raise ValueError("Live open-day count differs from daily observations")
        print(f"{year}: first opening {observed.first_open}, {observed.open_days} days so far")
    records = {(f.year, f.issue): f for f in saved}
    for issue in ISSUE_DATES:
        if year >= FIRST_FORECAST_YEAR and today >= issue.day(year):
            if (year, issue.name) not in records:
                raise ValueError(f"Missing {year} {issue.name} forecast. Check Observatory update.")
    if 2027 <= year <= 2036 and today >= date(year, 6, 1):
        if not (plans / f"{year}.json").exists():
            print("::warning::June 1 planning record missing. Do not backfill.")
    for f in saved:
        live = next(
            (s for s in site["saved"] if (s["year"], s["issue"]) == (f.year, f.issue)), None
        )
        if not live or live["days"] != f.days or live["score"] != score(f, rows):
            raise ValueError(f"Live forecast or score mismatch for {f.year} {f.issue}")
        if f.year == year:
            print(f"{f.issue}: saved {f.saved_on}, {f.days} days, score {live['score']}")
            if today >= date(year, 12, 15) and not (live["score"] or {}).get("final"):
                raise ValueError("Check November 30 final data and scoring")
    if year >= 2027 and today.month == 12 and site["priceTest"]["through"] < year:
        print("::warning::Annual review pending. See docs/operations.md before publication.")
    print(f"Live data verified through {latest.day}")


def fetch(path):
    with urlopen(
        Request(
            URL + path,
            headers={"User-Agent": "ArcticSeaIceMonitor/1.0", "Cache-Control": "no-cache"},
        ),
        timeout=20,
    ) as response:
        return response.read()


def verify_gaspulse(public, expected, now):
    if public != expected:
        raise ValueError("Published GasPulse ledger differs from the committed data")
    if public.get("failed"):
        raise ValueError("Latest TTF fetch failed")
    success = datetime.fromisoformat(public.get("lastSuccess") or public["checked"])
    if not 0 <= (now - success).total_seconds() <= 12 * 3600:
        raise ValueError("GasPulse refresh overdue")
    if not 1 <= (now.date() - date.fromisoformat(public["close"])).days <= 5:
        raise ValueError("TTF close missing or not final")
    if public.get("matchedFailed") or public.get("adaptiveFailed") or public.get("selectorFailed"):
        raise ValueError("Live TTF forecast or contract check failed")
    if public.get("paperFailed"):
        raise ValueError("Paper book missing a contract price or update")
    if "trial252" in public:
        from gaspulse.forward252 import N
        from gaspulse.forward252 import verify as verify_rules

        trial = public["trial252"]
        rows = trial["members"]
        closed = sum("net" in r for r in rows.values())
        if trial["lock"] != verify_rules() or len(rows) > N or ("final" in trial) != (closed == N):
            raise ValueError("Invalid forward trial or model freeze")
        for day, r in rows.items():
            order = public["paper"]["orders"][day]
            if (
                r["size"] != order["sizing"]["size"]
                or r["sides"] != order["sides"]
                or r["symbol"] != order["symbol"]
                or r.get("net") != order["sizing"].get("net")
            ):
                raise ValueError("Paper trial and ledger disagree")
        print(f"Locked trial: {len(rows)} issued, {closed} closed, {len(trial['missed'])} missed")
    for day, row in public.get("matched", {}).items():
        if row.get("suspended"):
            print(f"::warning::TTF forecast suspended for {day}")
        if row.get("result") and (row["progress"] != 7 or row["result"]["end"] <= day):
            raise ValueError("Inconsistent TTF settlement")
    print(f"GasPulse price history through {public['close']}, refreshed {success.isoformat()}")


def check_gas():
    if b"GasPulse" not in fetch("/"):
        raise ValueError("Homepage unavailable")
    verify_gaspulse(
        json.loads(fetch("/data/gaspulse.json")),
        json.loads((paths.ROOT / "data/observatory/gaspulse.json").read_text()),
        datetime.now(UTC),
    )


def check_arctic():
    today = datetime.now(UTC).date()
    rows = read_table(paths.DAILY_TABLE)
    snapshot = json.loads(fetch("/data/arctic.json"))
    if b"GasPulse" not in fetch("/arctic/"):
        raise ValueError("Observatory unavailable")
    public = snapshot["observatory"]
    if public != outlook.dashboard(rows):
        raise ValueError("Observatory differs from committed issues or observations")
    issues = public["issues"]
    if not issues or (today - date.fromisoformat(issues[-1]["issued"][:10])).days > 1:
        raise ValueError("No recent short-range outlook")
    if not issues[-1]["trendIssued"]:
        raise ValueError("Latest outlook lacks an ice-trend forecast")
    verify(today, rows, snapshot["site"], snapshot["maps"], load_all(paths.FORECASTS), PLANS, 5)
    for name in ("maps", "site", "observatory"):
        if json.loads(fetch(f"/data/{name}.json")) != snapshot[name]:
            raise ValueError(f"Public {name}.json differs from Arctic snapshot")
    print("Verified daily outlook", issues[-1]["issued"])


def check_with_retries(check):
    # Cloudflare can serve a previous asset during rollout. Always recheck the entire set.
    for delay in (0, 5, 10, 20, 40, 60):
        if delay:
            time.sleep(delay)
        try:
            check()
            return
        except (OSError, ValueError, KeyError, IndexError, StopIteration) as exc:
            if delay == 60:
                raise
            print(f"{check.__name__}: retry after {exc}", flush=True)


def main():
    import sys

    if "--record" in sys.argv:
        record_plan(datetime.now(UTC).date(), read_table(paths.DAILY_TABLE), PLANS)
        return
    if "--arctic-only" not in sys.argv:
        check_with_retries(check_gas)
    if "--gas-only" not in sys.argv:
        check_with_retries(check_arctic)


if __name__ == "__main__":
    main()

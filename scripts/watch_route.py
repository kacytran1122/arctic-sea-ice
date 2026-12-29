"""Check GME for review and settle locked calls only from verified releases."""

import re
import subprocess
from datetime import UTC, datetime, timedelta
from pathlib import Path
from runpy import run_path

study = run_path(str(Path(__file__).with_name("route_ttf.py")))
ROOT, inputs, issue_call, old, read, replay, save, shift = (
    study[k] for k in "ROOT inputs issue_call old read replay save shift".split()
)

URL = "https://gme.mercatoelettrico.org/Home/Newsletter"


def latest(html, today):
    dates = re.findall(r"/Newsletter/(\d{8})newsletter\.pdf", html, re.I)
    return max(d for d in dates if d <= today.strftime("%Y%m%d"))


def update(now):
    folder = ROOT / "data/observatory"
    panel, route = inputs()
    calls = read("observatory/route-calls.json")
    today = now.date()
    month = today.isoformat()[:7]
    target = shift(month, 1)
    status = dict(checked=now.isoformat(), review=False, failed=False)
    try:
        page = subprocess.check_output(
            ["curl", "-fsSL", "--retry", "1", "--max-time", "40", URL]
        ).decode()
        stamp = latest(page, today)
        status["latest"] = datetime.strptime(stamp, "%Y%m%d").date().isoformat()
        status["review"] = status["latest"] > max(r["date"] for r in route["ttf"].values())
    except (ValueError, subprocess.CalledProcessError):
        status["failed"] = True
        print("::warning::GME archive check unavailable")
    if (today + timedelta(days=1)).day == 1 and target not in calls:
        ice = shift(target, -2)
        if ice not in route["ice"]:
            import tempfile

            ims = run_path(str(ROOT / "scripts/ims_route.py"))
            with tempfile.TemporaryDirectory() as tmp:
                cache = Path(tmp)
                day = datetime.strptime(ice + "-15", "%Y-%m-%d").date()
                sample = ims["sample"](cache, day, ims["corridor"](cache))
                route["ice"][ice] = sample
                save(ROOT / "data/ims-route.json", route["ice"])
        if not status["review"] and not status["failed"]:
            _, history = replay(panel, route, month)
            calls[target] = issue_call(panel, route, history, target, now)
            save(folder / "route-calls.json", calls)
        else:
            print("::warning::GME release needs verification before forecast")
    results = read("observatory/route-results.json")
    for key in calls:
        label = old["outcome"](route, key, shift(key, -1))
        if key not in results and label.get("known", "9999") <= today.isoformat():
            results[key] = label
    save(folder / "route-results.json", results)
    save(folder / "route-status.json", status)


if __name__ == "__main__":
    update(datetime.now(UTC))

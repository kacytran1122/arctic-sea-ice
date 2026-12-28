"""Run with Python 3.14, a saved NOAA index, and a scratch directory."""

import json
import re
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from datetime import date, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory

from ais_screen import INDEX, roster, screen

DAYS = [(date(2026, 7, 1) + timedelta(days=i)).isoformat() for i in range(153)]


def audit(args):
    day, folder, published, ships = args
    from compression import zstd

    target = folder / (day + ".json")
    name = f"ais-{day}.csv.zst"
    if name not in published:
        return None
    if target.exists():
        return json.loads(target.read_text())
    try:
        with TemporaryDirectory(dir=folder) as tmp:
            path = Path(tmp) / name
            subprocess.run(
                [
                    "curl",
                    "-fsSL",
                    "--retry",
                    "3",
                    "--max-time",
                    "300",
                    INDEX + name,
                    "-o",
                    str(path),
                ],
                check=True,
            )
            with zstd.open(path, "rt", encoding="utf-8-sig", newline="") as stream:
                result = screen(stream, ships)
        if not result["messages"]:
            raise ValueError(day)
        target.write_text(json.dumps(result))
        print(
            day,
            result["messages"],
            result["bering"],
            len(result["candidates"]),
            file=sys.stderr,
            flush=True,
        )
        return result
    except (OSError, ValueError, subprocess.CalledProcessError) as e:
        print(day, e, file=sys.stderr)
        return None


if __name__ == "__main__":
    trips, ships = roster()
    published = set(re.findall(r"ais-2026-\d\d-\d\d\.csv\.zst", Path(sys.argv[1]).read_text()))
    folder = Path(sys.argv[2])
    folder.mkdir(exist_ok=True)
    with ProcessPoolExecutor(max_workers=5) as pool:
        rows = list(pool.map(audit, [(d, folder, published, ships) for d in DAYS]))
    if any(not r and f"ais-{d}.csv.zst" in published for d, r in zip(DAYS, rows, strict=True)):
        raise SystemExit("Incomplete scan. Retry before publishing.")
    print(
        json.dumps(
            dict(
                voyages=len(trips),
                ships=ships,
                days={
                    day: ([r["messages"], r["bering"], len(r["candidates"])] if r else None)
                    for day, r in zip(DAYS, rows, strict=True)
                },
            ),
            indent=2,
        )
    )

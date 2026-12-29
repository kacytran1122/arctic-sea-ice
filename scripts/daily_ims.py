"""Extract operational daily IMS fractions, reusing the frozen route mask."""

import json
from datetime import date, timedelta
from pathlib import Path
from runpy import run_path

import numpy as np

ims = run_path(str(Path(__file__).with_name("ims_route.py")))
ROOT = ims["ROOT"]
MASK = ROOT / "data/ims-cells.json"
ICE = ROOT / "data/observatory/daily-ims.json"


def mask(cache):
    if not MASK.exists():
        idx = np.sort(ims["corridor"](cache))
        segments = np.split(idx, np.flatnonzero(np.diff(idx) > 1) + 1)
        MASK.write_text(json.dumps([[int(a[0]), int(a[-1]) + 1] for a in segments]) + "\n")
    return np.concatenate([np.arange(a, b) for a, b in json.loads(MASK.read_text())])


def extract(cache, index, day):
    obs = ims["sample"](cache, day, index)
    return [obs["ice"], obs["marine"], obs["processed"], obs["sha256"]]


def fraction(ledger, anchor):
    day = anchor - timedelta(days=7)
    obs = ledger.get(str(day))
    if not obs or not day - timedelta(days=2) <= date.fromisoformat(obs[2]) <= day:
        return None
    if not 0 <= obs[0] <= obs[1] or not obs[1]:
        raise ValueError("Bad IMS count")
    return obs[0] / obs[1]


def save(ledger):
    ICE.write_text(json.dumps(ledger, sort_keys=True, indent=1) + "\n")


if __name__ == "__main__":
    import sys

    cache = Path(sys.argv[1])
    idx = mask(cache)
    ledger = json.loads(ICE.read_text()) if ICE.exists() else {}
    for f in sorted(cache.glob("????-??-??.gz"), reverse=True):
        if f.stem in ledger or f.stem < "2017-10-16" or f.stem > "2026-12-21":
            continue
        try:
            ledger[f.stem] = extract(cache, idx, date.fromisoformat(f.stem))
        except (ValueError, OSError) as e:
            print(f, e, flush=True)
        if len(ledger) % 100 == 0:
            save(ledger)
            print(len(ledger), flush=True)
    save(ledger)

"""Stage the last validated Arctic snapshot and independent market ledgers offline."""

import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def stage(root=ROOT):
    source = root / "data"
    target = root / "web/public/data"
    target.mkdir(parents=True, exist_ok=True)
    for name in ("arctic.json", "lab.json"):
        shutil.copyfile(source / "published" / name, target / name)
    bundle = json.loads((target / "arctic.json").read_text())
    for name in ("site", "maps", "observatory"):
        (target / f"{name}.json").write_text(
            json.dumps(bundle[name], separators=(",", ":"), allow_nan=False)
        )
    for name in ("daily-ttf.json", "gas-spread.json", "gaspulse.json"):
        shutil.copyfile(source / "observatory" / name, target / name)


if __name__ == "__main__":
    stage()

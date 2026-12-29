"""Offline historical replay. Never write to the live ledger."""

import json

from . import agent, confidence, study
from .extended import DATA

CARD = study.ROOT / "web/data/checkpoint.json"
N = confidence.CHECKPOINT


def panel(rows):
    dates = sorted(rows)
    if len(dates) < N:
        raise ValueError("Incomplete checkpoint")
    curve = []
    hits = 0
    for i, day in enumerate(dates):
        r = rows[day]
        hits += int(r["signal"] == r["actual"])
        if i >= N:
            old = rows[dates[i - N]]
            hits -= int(old["signal"] == old["actual"])
        if i >= N - 1:
            curve.append([dates[i - N + 1], day, r["end"], hits])
    blocks = []
    for stop in range(len(dates), N - 1, -N):
        block = {d: rows[d] for d in dates[stop - N : stop]}
        blocks.append(
            dict(
                confidence.summary(block),
                end=rows[dates[stop - 1]]["end"],
                fallback=sum(r["physical"] is None for r in block.values()),
            )
        )
    return dict(
        origins=len(rows),
        curve=curve,
        blocks=blocks,
        exceeded=sum(point[3] / N > 0.572 for point in curve),
    )


def simulate():
    experts = json.loads(agent.AUDIT.read_text())
    original = json.loads((DATA / "seven.json").read_text())
    paired = json.loads(confidence.AUDIT.read_text())
    if not paired.keys() <= original.keys() <= experts.keys():
        raise ValueError("Missing forecast dates")
    rows = {}
    for day, r in sorted(experts.items()):
        if not "2022-01-01" <= day <= str(study.END):
            continue
        if not day < r["end"] <= str(study.END):
            raise ValueError("Invalid target date")
        price = r["votes"]["return21"]
        for archive in (original, paired):
            if day in archive:
                other = archive[day]
                if (other["end"], other["actual"]) != (r["end"], r["actual"]):
                    raise ValueError(f"Outcome mismatch at {day}")
        if day in paired and paired[day]["base"] != price:
            raise ValueError(f"Benchmark mismatch at {day}")
        rows[day] = paired.get(
            day,
            dict(
                signal=price,
                base=price,
                physical=None,
                switched=False,
                end=r["end"],
                actual=r["actual"],
            ),
        )
    if len(original) != 1051 or sum(rows[d]["base"] == rows[d]["actual"] for d in original) != 601:
        raise ValueError("Original benchmark mismatch")
    return dict(
        all=panel(rows), original=panel({d: rows[d] for d in original}), matched=panel(paired)
    )


if __name__ == "__main__":
    study.write(CARD, simulate())

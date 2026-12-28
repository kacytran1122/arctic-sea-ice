"""Offline Chronos-2 transfer, independent of gas labels."""

import csv
import json
import sys
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import torch
from chronos import Chronos2Pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]
DAY = timedelta(days=1)
with (ROOT / "data/daily.csv").open() as f:
    source = {date.fromisoformat(r["day"]): r for r in csv.DictReader(f)}


def ice(d):
    return [
        float(source.get(d, {}).get(k) or "nan")
        for k in ("kara", "laptev", "east_siberian", "chukchi")
    ]


def observed(d):
    return d in source and np.isfinite(ice(d)).all()


def usual(d):
    dates = (d.replace(year=y) + j * DAY for y in range(d.year - 20, d.year) for j in range(-7, 8))
    a = [int(source[t]["open"]) for t in dates if observed(t) and source[t]["final"] == "1"]
    return (1 + sum(a)) / (2 + len(a))


days = [date(y, m, 7) for y in range(1990, 2027) for m in (8, 9, 10) if observed(date(y, m, 7))]
assert len([d for d in days if d.year >= 2004]) == 69
torch.set_num_threads(4)
torch.manual_seed(20261228)
model = Chronos2Pipeline.from_pretrained(sys.argv[1], device_map="cpu", dtype=torch.float32)
batch = [
    dict(target=np.asarray([ice(d - i * DAY) for i in range(738, 8, -1)], dtype="float32").T)
    for d in days
]
qs, _ = model.predict_quantiles(
    batch, prediction_length=9, quantile_levels=[0.5], batch_size=32, cross_learning=False
)
x = np.clip(np.stack([a[:, 8, 0].numpy() for a in qs]), 0, 100)
assert x.shape == (len(days), 4) and np.isfinite(x).all()
y = np.array([int(source[d]["open"]) for d in days])
train = np.array([d.year < 2004 for d in days])
z = StandardScaler().fit(x[train])
clf = LogisticRegression(C=1).fit(z.transform(x[train]), y[train])
probs = clf.predict_proba(z.transform(x))[:, 1]
out = dict(
    mean=z.mean_.tolist(),
    scale=z.scale_.tolist(),
    beta=clf.coef_[0].tolist(),
    intercept=float(clf.intercept_[0]),
    n=int(train.sum()),
    rows=[
        dict(
            month=str(d)[:7],
            ice=v.tolist(),
            p=float(p),
            usual=usual(d),
            open=int(label),
            final=source[d]["final"] == "1",
        )
        for d, v, p, label in zip(days, x, probs, y, strict=True)
        if d.year >= 2004
    ],
)
Path(sys.argv[2]).write_text(json.dumps(out, allow_nan=False, indent=1) + "\n")

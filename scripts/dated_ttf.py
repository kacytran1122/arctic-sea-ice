"""Publication-gated one-month replay. Protocol in docs/dated-ttf.md."""

import json
from calendar import monthrange
from datetime import date
from decimal import Decimal
from itertools import product
from math import isfinite, log
from pathlib import Path

from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]


def shift(month, delta):
    y, m = map(int, month.split("-"))
    carry, index = divmod(m - 1 + delta, 12)
    return f"{y + carry}-{index + 1:02}"


def summer_direction(target, july, september, percent):
    """Bound the comparison without estimating or storing an August price."""
    change = Decimal(percent) / 100
    step = Decimal(1).scaleb(Decimal(percent).as_tuple().exponent) / 200
    low, high = change - step, change + step
    if target.endswith("-09"):
        return True if low > 0 else False if high < 0 else None
    j, s = Decimal(str(july)), Decimal(str(september))
    half = Decimal("0.005")
    if s - half > (j + half) * (1 + high):
        return True
    if s + half < (j - half) * (1 + low):
        return False
    return None


def outcome(data, target, origin):
    price = data["ttf"]
    if origin in price and target in price:
        return dict(
            outcomeSource=price[target]["source"],
            known=max(price[t]["date"] for t in (target, origin)),
            actual=price[target]["value"] > price[origin]["value"],
        )
    year = target[:4]
    pct = data.get("septemberPct", {}).get(year)
    july, sep = price.get(year + "-07"), price.get(year + "-09")
    if pct and july and sep and target[-2:] in ("08", "09"):
        actual = summer_direction(target, july["value"], sep["value"], pct)
        if actual is not None:
            return dict(
                actual=actual,
                known=max(july["date"], sep["date"]),
                outcomeSource=sep["source"],
                septemberPct=pct,
            )
    return dict(gap="Missing " + (origin if origin not in price else target) + " TTF")


def prepare(data, target, *, issue=None, inputs_only=False):
    origin = shift(target, -1)
    cutoff = origin + "-" + str(monthrange(*map(int, origin.split("-")))[1])
    if issue is not None:
        cutoff = min(cutoff, issue)
    price, ice = data["ttf"], data["ice"]
    row = dict(target=target, cutoff=cutoff)

    def known(series, month):
        return month in series and series[month]["date"] <= cutoff

    last, prior = shift(origin, -1), shift(origin, -13)
    key = next((k for k in (last, shift(last, -1)) if known(price, k)), None)
    if key is None:
        return dict(**row, gap="No recent TTF release")
    if known(ice, last) and known(ice, prior):
        delta = ice[last]["value"] - ice[prior]["value"]
    elif known(ice, last) and known(data.get("tie", {}), last):
        delta = 0
        row["tieDate"] = data["tie"][last]["date"]
    else:
        return dict(**row, gap="Missing ice report")
    label = {} if inputs_only else outcome(data, target, origin)
    if "gap" in label:
        return dict(**row, **label)
    features = [int(target[-2:]) == i for i in range(1, 13)]
    features.extend([log(price[key]["value"]), delta])
    return dict(
        **row,
        features=features,
        priceMonth=key,
        iceMonth=last,
        priceDate=price[key]["date"],
        priceSource=price[key]["source"],
        iceSource=ice[last]["source"],
        iceDate=ice[last]["date"],
        **label,
    )


def predict(history, row):
    train = [r for r in history if "actual" in r and r["known"] <= row["cutoff"]]
    if len(train) < 12:
        return dict(target=row["target"], cutoff=row["cutoff"], gap="Training history too short")
    calls = {}
    for name, end in (("base", 13), ("ice", 14)):
        model = make_pipeline(StandardScaler(), Ridge(alpha=1))
        model.fit([r["features"][:end] for r in train], [1 if r["actual"] else -1 for r in train])
        calls[name] = bool(model.predict([row["features"][:end]])[0] > 0)
    return dict(
        **{k: v for k, v in row.items() if k != "features"},
        **calls,
        n=len(train),
        through=max(r["known"] for r in train),
    )


def run(data):
    for series in ("ice", "ttf"):
        for m, r in data[series].items():
            if (
                date.fromisoformat(r["date"]).isoformat()[:7] <= m
                or not isfinite(r["value"])
                or r["value"] <= 0
            ):
                raise ValueError((series, m))
    history = []
    rows = []
    for year in range(2012, 2026):
        for month in range(1, 13):
            row = prepare(data, f"{year}-{month:02}")
            if year >= 2015:
                rows.append(row if "gap" in row else predict(history, row))
            history.append(row)
    return summarize(rows)


def summarize(rows):
    calls = [r for r in rows if "actual" in r]

    def difference(r):
        return int(r["ice"] == r["actual"]) - int(r["base"] == r["actual"])

    gains = [
        sum(difference(r) for r in calls if r["target"].startswith(str(y)))
        for y in sorted({r["target"][:4] for r in rows})
    ]
    p = sum(
        sum(a * b for a, b in zip(signs, gains, strict=True)) >= sum(gains)
        for signs in product([-1, 1], repeat=len(gains))
    ) / 2 ** len(gains)
    return dict(
        n=len(calls),
        base=sum(r["base"] == r["actual"] for r in calls),
        ice=sum(r["ice"] == r["actual"] for r in calls),
        wins=sum(difference(r) > 0 for r in calls),
        losses=sum(difference(r) < 0 for r in calls),
        p=p,
        gains=gains,
        rows=rows,
    )


def extended(data, supplement):
    if data["ice"].keys() & supplement["ice"].keys():
        raise ValueError("Supplement would replace original ice")
    return {**data, **supplement, "ice": data["ice"] | supplement["ice"]}


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--extended", action="store_true")
    extra = parser.parse_args().extended
    data = json.loads((ROOT / "data/ttf-releases.json").read_text())
    if extra:
        data = extended(data, json.loads((ROOT / "data/ttf-supplement.json").read_text()))
    result = run(data)
    output = "extended-ttf.json" if extra else "dated-ttf.json"
    (ROOT / "web/data" / output).write_text(json.dumps(result, indent=1, allow_nan=False) + "\n")
    print({k: v for k, v in result.items() if k != "rows"})

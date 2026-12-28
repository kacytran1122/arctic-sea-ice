"""Run the locked paired gas study with local Chronos-2 weights."""

import csv
import json
import sys
from pathlib import Path

import numpy as np
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]
NAMES = ("Chronos-2", "Ridge", "Random forest")


def inputs():
    anomalies = json.loads((ROOT / "data/gas-ice.json").read_text())
    months = [str(m) for m in np.arange("1999-02", "2026-11", dtype="datetime64[M]")]
    if list(anomalies) != months:
        raise ValueError("Incomplete ice panel")
    with (ROOT / "data/prices.csv").open() as f:
        prices = {r["month"]: float(r["gas_europe"]) for r in csv.DictReader(f) if r["gas_europe"]}
    price = np.array([prices[m] for m in ["1999-01", *months]])
    y = np.log(price[1:] / price[:-1])
    x = np.array(list(anomalies.values()))
    if not np.isfinite([y, x]).all():
        raise ValueError("Incomplete series")
    targets = [i for i, m in enumerate(months) if m >= "2004-08" and m[5:] in ("08", "09", "10")]
    return months, y, x, targets


def chronos_input(y, x, t, ice):
    obj = dict(target=y[: t - 1].astype("float32"))
    if ice:
        obj.update(
            past_covariates={"ice": x[: t - 1].astype("float32")},
            future_covariates={"ice": x[t - 1 : t + 1].astype("float32")},
        )
    return obj


def features(y, x, t, ice):
    i = np.arange(12, t + 1)
    phase = 2 * np.pi * ((i + 1) % 12 + 1) / 12
    cols = [y[i - k] for k in (2, 3, 6, 12)] + [np.sin(phase), np.cos(phase)]
    if ice:
        cols.extend([x[i], x[i - 1]])
    return np.column_stack(cols)


def fit(weights, y, x, targets):
    import torch
    from chronos import Chronos2Pipeline

    torch.set_num_threads(4)
    torch.manual_seed(20261228)
    pipe = Chronos2Pipeline.from_pretrained(str(weights), device_map="cpu", dtype=torch.float32)
    forecasts = {}
    for ice in (False, True):
        print("With ice" if ice else "Without ice", flush=True)
        batch = [chronos_input(y, x, t, ice) for t in targets]
        quantiles, _ = pipe.predict_quantiles(
            batch, prediction_length=2, quantile_levels=[0.5], batch_size=16, cross_learning=False
        )
        forecasts[NAMES[0], ice] = np.array([q[0, 1, 0].item() for q in quantiles])
        for name in NAMES[1:]:
            out = []
            for t in targets:
                z = features(y, x, t, ice)
                model = (
                    make_pipeline(StandardScaler(), Ridge(alpha=1))
                    if name == "Ridge"
                    else RandomForestRegressor(
                        n_estimators=128, min_samples_leaf=5, random_state=20261228
                    )
                )
                model.fit(z[:-2], y[12 : t - 1])
                out.append(model.predict(z[-1:])[0])
            forecasts[name, ice] = np.array(out)
            print(name, "complete", flush=True)
    return forecasts


def compare(right, benchmark, order):
    delta = right.astype(int) - benchmark.astype(int)
    draws = delta.reshape(-1, 3).mean(axis=1)[order].mean(axis=1)
    tail = 0.05 / 18
    interval = np.quantile(draws, [tail, 1 - tail]) * 100
    return dict(
        gain=int(delta.sum()),
        wins=int((delta > 0).sum()),
        losses=int((delta < 0).sum()),
        interval=interval.tolist(),
    )


def evaluate(months, y, targets, forecasts):
    actual = y[targets] > 0
    calendar = np.array([sum(y[t - 12 * k] > 0 for k in range(1, 6)) >= 3 for t in targets])
    base = calendar == actual
    order = np.random.default_rng(20261228).integers(23, size=(100000, 23))
    results = []
    for name in NAMES:
        pair = []
        for ice in (False, True):
            values = forecasts[name, ice]
            if values.shape != (69,) or not np.isfinite(values).all():
                raise ValueError("Invalid forecast")
            right = (values > 0) == actual
            pair.append(
                dict(
                    hits=int(right.sum()),
                    calls=(values > 0).tolist(),
                    vsCalendar=compare(right, base, order),
                )
            )
        extra = compare(
            np.array(pair[1]["calls"]) == actual, np.array(pair[0]["calls"]) == actual, order
        )
        results.append(
            dict(
                name=name,
                plain=pair[0],
                ice=pair[1],
                extra=extra,
                passes=min(extra["interval"][0], pair[1]["vsCalendar"]["interval"][0]) > 0,
            )
        )
    return dict(
        months=[months[i] for i in targets],
        actual=actual.tolist(),
        calendar=calendar.tolist(),
        baseline=int(base.sum()),
        results=results,
    )


if __name__ == "__main__":
    months, y, x, targets = inputs()
    report = evaluate(months, y, targets, fit(Path(sys.argv[1]).resolve(), y, x, targets))
    (ROOT / "web/public/gas-models.json").write_text(json.dumps(report, indent=1) + "\n")
    print(report["baseline"])
    for r in report["results"]:
        print(r["name"], r["plain"]["hits"], r["ice"]["hits"], r["extra"], r["passes"])

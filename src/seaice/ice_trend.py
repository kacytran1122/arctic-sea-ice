"""Frozen ice-trend model shared by the historical and prospective comparisons."""

from datetime import date, timedelta

from sklearn.ensemble import ExtraTreesClassifier

SEED = 20261228


def features(valid, day, target):
    past = [valid.get(day - timedelta(days=i)) for i in range(15)]
    if None in past:
        return None
    x = [target.timetuple().tm_yday, day.year, int(past[0].open)]
    x.extend(sum(r.open for r in past[:n]) / n for n in (3, 7, 14))
    for sea in ("kara", "laptev", "east_siberian", "chukchi"):
        level = getattr(past[0], sea)
        x.append(level)
        x.extend(level - getattr(past[n], sea) for n in (3, 7, 14))
    return x


def training(year, examples):
    start = date(year - 20, 1, 1)
    stop = date(year, 1, 1) - timedelta(days=8)
    return [t for t, x in examples.items() if start <= t <= stop and x is not None]


def probabilities(valid, examples, year, targets):
    train = training(year, examples)
    model = ExtraTreesClassifier(
        n_estimators=128, min_samples_leaf=5, max_features=0.8, random_state=SEED
    )
    model.fit([examples[t] for t in train], [valid[t].open for t in train])
    probs = model.predict_proba([examples[t] for t in targets]) @ model.classes_.astype(float)
    return {t: float(0.75 * p + 0.25 * examples[t][2]) for t, p in zip(targets, probs, strict=True)}

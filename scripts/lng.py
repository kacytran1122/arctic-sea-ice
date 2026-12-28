"""Frozen six-month replay, see docs/lng.md."""

import json

from seaice import paths

PUBLIC = paths.SITE_DATA.parent
# CHNL July through October departures, Asia departures, then GECF
# August through October monthly rate movement (-1 down, 0 flat).
DATA = {
    2024: ([21, 24, 21, 24], [7, 11, 8, 8], [-1, -1, -1]),
    2025: ([19, 14, 22, 25], [5, 5, 9, 12], [-1, 0, 0]),
}


def outcomes():
    months = {}
    for year, (total, asia, rates) in DATA.items():
        for i in range(1, 4):
            months[f"{year}-{7 + i:02}"] = [
                rates[i - 1] > 0,
                total[i] > total[i - 1],
                asia[i] * total[i - 1] > asia[i - 1] * total[i],
            ]
    return months


def replay():
    months = outcomes()
    ice = json.loads((PUBLIC / "monthly-signal.json").read_text())["ice"]
    lookup = {(r["issue"], r["lead"]): r for r in ice}
    results = []
    for lead in (1, 3, 7, 14):
        rows = [lookup[f"{y}-{day}", lead] for y in DATA for day in ("07-31", "08-31", "09-30")]
        assert [r["target"][:7] for r in rows] == list(months)
        for j, market in enumerate(["Charter rates", "Sabetta departures", "Asia-bound share"]):
            actual = [a[j] for a in months.values()]
            scores = {}
            for model in ("original", "trend"):
                up = [(r[model] - r["normal"]) * (-1 if j == 0 else 1) >= 0 for r in rows]
                hits = [a == b for a, b in zip(actual, up, strict=True)]
                scores[model] = [sum(hits[:3]), sum(hits[3:])]
            results.append(
                dict(market=market, lead=lead, baseline=max(sum(actual), 6 - sum(actual)), **scores)
            )
    return dict(months=months, results=results)


if __name__ == "__main__":
    (PUBLIC / "lng.json").write_text(json.dumps(replay(), indent=1) + "\n")

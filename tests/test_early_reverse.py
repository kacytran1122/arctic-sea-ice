import json
from datetime import date, timedelta

from gaspulse import accuracy
from gaspulse import early_reverse as early


def test_early_ledger_and_rolling_windows():
    rows = json.loads(early.AUDIT.read_text())["rows"]
    card = json.loads(early.CARD.read_text())
    assert early.summary(rows) == card
    assert len(card["curve"]) == 247
    assert card["n"] == 498 and card["hits"] == 283 and card["base"] == 307
    assert card["changed"] == 62 and card["band"] == 19
    assert all(d < r["end"] < "2022" for d, r in rows.items())
    for d, r in rows.items():
        estimate = accuracy.decide(d, r["base"], r["state"], rows)["estimate"]
        assert estimate == r["estimate"]
        assert (r["trial"] != r["base"]) == (0.5 <= estimate < 0.55)
    for start, end, base, hits, count in card["curve"]:
        selected = [r for d, r in rows.items() if start <= d <= end]
        assert start >= "2020" and len(selected) == 252
        assert sum(r["actual"] == r["trial"] for r in selected) == hits
        assert sum(r["actual"] == r["base"] for r in selected) == base
        assert sum(r["trial"] != r["base"] for r in selected) == count


def test_forecast_cannot_see_future_prices():
    start = date(2018, 1, 1)
    market = {start + timedelta(days=i): 30.0 + (i % 17) for i in range(800)}
    day = date(2020, 1, 2)
    first = early.evaluate(market)[str(day)]
    later = {d: v if d <= day else 80.0 for d, v in market.items()}
    second = early.evaluate(later)[str(day)]
    for key in ("state", "estimate", "hits", "n", "base", "trial"):
        assert first[key] == second[key]
    assert early.evaluate({**market, date(2022, 1, 1): 999.0}) == early.evaluate(market)

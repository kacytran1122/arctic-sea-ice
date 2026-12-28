import math

import pytest

from seaice import prices
from seaice.prices import SERIES, merge, parse_fred, read_prices, write_prices

CSV = "observation_date,IGREA\n2026-08-01,58.2\n2026-09-01,63.95\n2026-10-01,.\n2026-11-01,\n"


def test_reads_months_and_skips_blank_ones():
    assert parse_fred(CSV, "IGREA") == {"2026-08": 58.2, "2026-09": 63.95}


def test_refuses_a_reply_that_is_not_the_series_asked_for():
    with pytest.raises(ValueError, match="IGREA"):
        parse_fred("<html>busy</html>", "IGREA")


def test_prices_survive_a_round_trip_through_the_table(tmp_path):
    table = {"2026-08": {"gas_europe": 11.5, "oil": 70.0}, "2026-09": {"gas_europe": 12.0}}
    write_prices(tmp_path / "prices.csv", table)
    assert read_prices(tmp_path / "prices.csv") == table


def test_merge_lines_the_series_up_by_month():
    merged = merge({"a": {"2026-08": 1.0}, "b": {"2026-07": 2.0, "2026-08": 3.0}})
    assert merged == {"2026-07": {"b": 2.0}, "2026-08": {"a": 1.0, "b": 3.0}}


def test_download_asks_for_every_series(monkeypatch):
    asked = []

    def reply(series_id):
        asked.append(series_id)
        return f"observation_date,{series_id}\n2026-08-01,1.5\n"

    monkeypatch.setattr(prices, "_read", reply)
    table = prices.download_prices()
    assert sorted(asked) == sorted(s.fred_id for s in SERIES)
    assert all(math.isclose(v, 1.5) for v in table["2026-08"].values())

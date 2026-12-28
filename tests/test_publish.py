"""Runs on the real daily table that is kept in git."""

import json
from dataclasses import replace
from datetime import date

import pytest

from seaice import cli, paths
from seaice.daily import read_table, write_table
from seaice.forecast import JULY, JUNE, ice_inputs, ridge_forecast, season_trend
from seaice.ledger import load_all
from seaice.publish import (
    Voyages,
    complete_open_days,
    make_forecast,
    open_spells,
    opening_json,
    read_voyages,
    score,
    ships_json,
    site_data,
)
from seaice.season import Season, all_seasons

LUCK = {"target": 2027, "checks": {"june": {"gain": 1.0}}}
PRICE_TEST = json.loads(paths.PRICE_TEST.read_text())
VOYAGES = read_voyages(paths.VOYAGES)


def page(rows, saved=(), luck=LUCK):
    return site_data(rows, all_seasons(rows), saved, luck, PRICE_TEST, VOYAGES)


@pytest.fixture(scope="module")
def rows():
    return [r for r in read_table(paths.DAILY_TABLE) if r.day <= date(2026, 12, 26)]


@pytest.fixture(scope="module")
def open_days(rows):
    return complete_open_days(all_seasons(rows))


@pytest.fixture(scope="module")
def june_2026(rows, open_days):
    known = [r for r in rows if r.day <= date(2026, 5, 31)]
    before = {y: d for y, d in open_days.items() if y < 2026}
    return make_forecast(known, before, JUNE, date(2026, 6, 1))


def test_known_seasons(open_days):
    assert open_days[2007] == 0  # ice blocked Vilkitsky Strait all summer
    assert open_days[2020] == max(open_days.values())
    assert all(open_days[y] == 0 for y in range(1979, 1995))


def test_a_live_forecast_matches_the_same_year_in_the_back_test(rows, open_days, june_2026):
    assert june_2026.ridge == round(ridge_forecast(ice_inputs(rows, JUNE), open_days, 2026), 1)
    assert june_2026.trend == round(season_trend(open_days, 2026), 1)
    assert june_2026.inputs_final


def test_knowing_the_answer_does_not_change_the_forecast(rows, open_days, june_2026):
    assert make_forecast(rows, open_days, JUNE, date(2026, 6, 1)) == june_2026


def test_no_forecast_before_the_ice_data_is_in(rows, open_days):
    known = [r for r in rows if r.day <= date(2026, 6, 20)]
    with pytest.raises(ValueError, match="does not reach 2026-06-23"):
        make_forecast(known, open_days, JULY, date(2026, 7, 1))


def test_no_score_before_mid_november(rows, june_2026):
    assert score(june_2026, [r for r in rows if r.day <= date(2026, 11, 14)]) is None


def test_score_turns_final_after_november(rows, june_2026):
    early = score(june_2026, [r for r in rows if r.day <= date(2026, 11, 20)])
    late = score(june_2026, rows)
    assert (early["final"], late["final"]) == (False, True)
    assert late["openDays"] == 51
    assert late["payout"] == 90_000
    assert late["miss"] == round(june_2026.days - 51, 1)


def test_open_spells_add_up_to_the_season(rows, open_days):
    for year in (1985, 2020, 2025):
        spells = open_spells(rows, year)
        lengths = [(date.fromisoformat(b) - date.fromisoformat(a)).days + 1 for a, b in spells]
        assert sum(lengths) == open_days[year]


def test_site_data_is_plain_json_and_complete(rows, june_2026):
    data = json.loads(json.dumps(page(rows, [june_2026])))
    assert data["next"]["year"] == 2027
    assert len(data["seasons"]) == 48
    assert data["prices"]["burn"]["expected"] > data["prices"]["warming"]["expected"]
    assert [y["year"] for y in data["tests"]["june"]["years"]] == list(range(2007, 2027))
    assert data["saved"][0]["score"]["final"]


def test_luck_check_is_dropped_once_the_test_years_move_on(rows):
    assert page(rows)["luck"] == LUCK["checks"]
    assert page(rows, luck=LUCK | {"target": 2026})["luck"] == {}


def test_the_page_gets_every_price_and_says_which_the_forecast_called(rows):
    links = page(rows)["priceTest"]["links"]
    assert [k["name"] for k in links] == ["gas_europe", "gas_gap", "bulk_freight", "sea_freight"]
    assert all(not k["forecastFound"] or k["found"] for k in links)


def test_usual_opening_date_ignores_the_season_being_forecast(rows):
    opening = opening_json(all_seasons(rows), 2027)
    assert opening["day"] == "2027-08-19"
    running = Season(2027, 1, date(2027, 7, 1), date(2027, 7, 1), False)
    assert opening_json([*all_seasons(rows), running], 2027) == opening


def test_ships_use_the_latest_year():
    ships = ships_json([Voyages(2025, 103, 3.2), Voyages(2026, 175, 6.15)])
    assert ships["latest"] == 2026
    assert ships["crossings"] == {"2025": 103, "2026": 175}
    assert ships["cargoShare"] == pytest.approx(0.0005)


def moved(rows, year, to):
    """The rows of one year, dated as if they came from another."""
    return [replace(r, day=r.day.replace(year=to)) for r in rows if r.day.year == year]


def without_ice(rows, start, end):
    blank = {"open": False, "kara": None, "laptev": None, "east_siberian": None, "chukchi": None}
    return [replace(r, **blank, final=False) if start <= r.day <= end else r for r in rows]


def year_2027(rows, last_day):
    whole = [r for r in rows if r.day.year < 2026] + moved(rows, 2025, 2026)
    return [r for r in whole + moved(rows, 2025, 2027) if r.day <= last_day]


def test_a_new_year_is_not_listed_before_its_season_starts(rows):
    data = page(year_2027(rows, date(2027, 1, 9)))
    assert (data["next"]["year"], data["seasons"][-1]["year"]) == (2027, 2026)


def test_a_running_season_is_listed_but_not_complete(rows):
    august = year_2027(rows, date(2027, 8, 20))
    last = page(august)["seasons"][-1]
    assert (last["year"], last["complete"]) == (2027, False)
    assert last["openDays"] > 0


def test_a_satellite_gap_in_the_window_saves_the_trend_line(rows):
    table = without_ice(year_2027(rows, date(2027, 6, 1)), date(2027, 5, 16), date(2027, 5, 22))
    past = complete_open_days(all_seasons(table))
    forecast = make_forecast(table, past, JUNE, date(2027, 6, 1))
    assert forecast.published == "trend"
    assert forecast.ridge == forecast.trend
    assert forecast.inputs == {}
    assert not forecast.inputs_final


def test_a_satellite_gap_does_not_break_the_page(rows):
    table = without_ice(rows, date(2025, 9, 1), date(2025, 9, 20))
    data = page(table)
    last = data["tests"]["june"]["years"][-1]
    assert last["year"] == 2026 and last["ridge"] == last["trend"]


def test_forecast_command_saves_once(rows, tmp_path, monkeypatch, capsys):
    table = tmp_path / "daily.csv"
    write_table([r for r in rows if r.day <= date(2026, 5, 31)], table)
    monkeypatch.setattr(paths, "DAILY_TABLE", table)
    monkeypatch.setattr(paths, "FORECASTS", tmp_path / "forecasts")
    cli.cmd_forecast(date(2026, 6, 1))
    cli.cmd_forecast(date(2026, 6, 2))
    assert "saved 2026-june.json" in capsys.readouterr().out
    assert [f.saved_on for f in load_all(tmp_path / "forecasts")] == ["2026-06-01"]

import json
import sys
from datetime import date
from unittest.mock import Mock

import pytest

from scripts.stage_site import stage
from seaice import build, cli, monitor, paths
from seaice.daily import DayRow
from seaice.download import DailyFile


def test_one_listing_drives_both_outputs(monkeypatch):
    day = date(2026, 12, 28)
    row = DayRow(day, False, 80.0, 90.0, 95.0, 60.0, False)
    files = [DailyFile(day, "https://example.org/latest.nc", False)]
    listing = Mock(return_value=files)
    monkeypatch.setattr(build, "list_daily_files", listing)
    monkeypatch.setattr(build, "fetch", lambda *_: None)
    monkeypatch.setattr(build, "read_table", lambda _: [row])
    assert build.update(day) == ([row], files)
    listing.assert_called_once_with(day.year)


def test_map_mismatch_preserves_prior_release(monkeypatch):
    day = date(2026, 12, 28)
    row = DayRow(day, False, 80.0, 90.0, 95.0, 60.0, False)
    monkeypatch.setattr(cli, "read_table", lambda _: [row])
    monkeypatch.setattr(cli, "update", lambda _: ([row], [DailyFile(day, "x", False)]))
    monkeypatch.setattr(cli.map_store, "refresh", lambda *_: {"latest": {"day": "2026-12-27"}})
    monkeypatch.setattr(cli, "write_table", lambda *_: pytest.fail("published partial observation"))
    monkeypatch.setattr(cli.map_store, "store", lambda *_: pytest.fail("published partial map"))
    with pytest.raises(ValueError, match="listing"):
        cli.cmd_update(day)


def test_gas_publish_without_ice_inputs(tmp_path):
    frozen = tmp_path / "data/published"
    frozen.mkdir(parents=True)
    bundle = {"maps": {"latest": {"day": "2026-12-28"}}, "site": {}, "observatory": {}}
    (frozen / "arctic.json").write_text(json.dumps(bundle))
    (frozen / "lab.json").write_text("{}")
    ledger = tmp_path / "data/observatory"
    ledger.mkdir()
    for name in ("gas-spread", "daily-ttf", "gaspulse"):
        (ledger / f"{name}.json").write_text(name)
    stage(tmp_path)
    target = tmp_path / "web/public/data"
    assert (target / "gaspulse.json").read_text() == "gaspulse"
    assert json.loads((target / "maps.json").read_text()) == bundle["maps"]


def test_gas_check_skips_arctic(monkeypatch):
    check = Mock()
    monkeypatch.setattr(monitor, "check_gas", check)
    monkeypatch.setattr(monitor, "read_table", lambda *_: pytest.fail("read ice data"))
    monkeypatch.setattr(sys, "argv", ["monitor", "--gas-only"])
    monitor.main()
    check.assert_called_once()


def test_retries_during_rollout_but_surfaces_persistent_error(monkeypatch):
    monkeypatch.setattr(monitor.time, "sleep", lambda *_: None)
    outcomes = iter([False, False, False, True])

    def check():
        if not next(outcomes, False):
            raise ValueError("old version")

    monitor.check_with_retries(check)
    with pytest.raises(ValueError, match="old version"):
        monitor.check_with_retries(check)


def test_snapshot_is_consistent():
    bundle = json.loads((paths.ROOT / "data/published/arctic.json").read_text())
    assert (
        bundle["maps"]["latest"]["day"]
        == bundle["site"]["dataThrough"]
        == bundle["observatory"]["ice"][-1]["day"]
    )


def test_price_commit_does_not_invalidate_ice_snapshot(tmp_path):
    from seaice.outlook import dashboard

    (tmp_path / "ice-source.json").write_text('{"x":1}')
    before = dashboard([], tmp_path)
    (tmp_path / "gaspulse.json").write_text('{"checked":"later"}')
    assert dashboard([], tmp_path) == before
    assert before["feeds"] == {"ice-source": {"x": 1}}
    snapshot = json.loads((paths.ROOT / "data/published/arctic.json").read_text())
    assert "gaspulse" not in snapshot["observatory"]["feeds"]

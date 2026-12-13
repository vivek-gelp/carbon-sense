import shutil
from pathlib import Path

import numpy as np
import pytest

from services.jobs.large_action import main, run

HERE = Path(__file__).parent
EC = HERE.parents[2] / "data/sources/energy_charts/samples"
EX = HERE.parents[2] / "data/sources/elexon/samples"
SOLAR = HERE.parent / "statement/samples/synthetic_solar_plant.csv"
START = "2026-11-01T00:00Z"
CODES = ["de", "fr", "ch", "at"]


@pytest.fixture(scope="module")
def raw(tmp_path_factory):
    d = tmp_path_factory.mktemp("raw")
    for folder in (EC, EX):
        for f in folder.glob("*.json"):
            shutil.copy(f, d / f.name)
    return str(d)


def daytime(mw):
    h = np.arange(48) % 24
    return np.where((h > 7) & (h < 15), mw * 1000.0, 0.0)          # kWh per hour


def test_small_plant_matches_the_rate_method_and_is_not_flagged(raw):
    r = run(raw, START, 48, "Germany", generation_kwh=daytime(5), countries=CODES)
    assert r["needed_with_without_run"] is False
    assert abs(r["difference_from_rate_method"]) < 0.005 and r["share_redirected_by_limits"] < 1e-6
    assert r["saving_kg"] > 0 and r["action"] == "generation"


def test_large_plant_is_flagged_and_runs_into_limits(raw):
    r = run(raw, START, 48, "Germany", generation_kwh=daytime(20_000), countries=CODES)
    assert r["needed_with_without_run"] is True and r["peak_share_of_zone_demand"] > 0.2
    assert r["share_redirected_by_limits"] > 0.01
    assert 0 < r["g_per_kwh"] < 1100
    assert "not a tradable credit" in r["kind"]


def test_load_and_great_britain(raw):
    r = run(raw, START, 48, "United Kingdom", load_kwh=np.full(48, 2_000_000.0), countries=CODES, with_elexon=True)
    assert r["action"] == "load" and r["caused_kg"] > 0 and r["needed_with_without_run"] is True


def test_bad_requests_stop(raw):
    with pytest.raises(ValueError):
        run(raw, START, 48, "Germany", countries=CODES)
    with pytest.raises(SystemExit, match="not modelled"):
        main(["--raw", raw, "--start", START, "--hours", "48", "--zone", "Atlantis", "--countries", "de,fr,ch,at", "--generation", str(SOLAR)])


def test_cli(raw, capsys):
    main(["--raw", raw, "--start", START, "--hours", "48", "--zone", "Germany", "--countries", "de,fr,ch,at", "--generation", str(SOLAR)])
    assert "with/without run" in capsys.readouterr().out

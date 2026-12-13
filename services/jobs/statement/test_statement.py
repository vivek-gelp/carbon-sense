import shutil
from pathlib import Path

import numpy as np
import pytest

from services.jobs.build_month import main as build
from services.jobs.statement import MeterFileError, buyer, impact_statement, main, read_hourly_csv

HERE = Path(__file__).parent
S = HERE / "samples"
EC = HERE.parents[2] / "data/sources/energy_charts/samples"
T0 = 1793491200


@pytest.fixture(scope="module")
def window(tmp_path_factory):
    out = tmp_path_factory.mktemp("w")
    build(["--raw", str(EC), "--start", "2026-11-01T00:00Z", "--hours", "48", "--countries", "de,fr,ch,at",
           "--now", "2026-12-12T00:00:00Z", "--out", str(out)])
    return out


def test_quarter_hours_are_summed_to_hours():
    q = read_hourly_csv(S / "synthetic_factory_meter_15min.csv", T0, 48)
    assert q[0] == pytest.approx(45.0) and q[12] == pytest.approx(120.0) and not np.isnan(q).any()
    assert np.isnan(read_hourly_csv(S / "synthetic_factory_meter_15min.csv", T0, 72)[48:]).all()   # no reading = NaN, not zero


def test_buyer_report_end_to_end(window):
    r = buyer(str(window), "Germany", str(S / "synthetic_factory_meter_15min.csv"), str(S / "synthetic_solar_plant.csv"))
    rep = r["report"]
    assert r["zone"] == "Germany" and r["state"] == "preliminary" and r["source"] and r["data_confidence_grade"]
    assert rep["consumption_kwh"] == pytest.approx(4560.0) and rep["hours_missing"] == 0
    assert rep["range_kg"][0] < rep["hourly_location_kg"] < rep["range_kg"][1]
    assert rep["volume_matched_share"] == 1.0 and 0.2 < rep["matched_share"] < 0.7     # certificates cover all, the sun does not
    assert rep["hourly_matched_kg"] < rep["hourly_location_kg"]


def test_impact_statement_end_to_end(window):
    r = impact_statement(str(window), "Germany", str(S / "synthetic_solar_plant.csv"),
                         str(S / "synthetic_battery_charge.csv"), str(S / "synthetic_battery_discharge.csv"))
    st = r["statement"]
    assert st["plant"]["generation_kwh"] > 5000 and st["plant"]["saving_kg"] > 0
    assert st["storage"]["round_trip_efficiency"] == pytest.approx(0.85)
    assert "never" in r["note"]


def test_bad_files_stop_with_a_reason(tmp_path, window):
    bad = tmp_path / "bad.csv"
    bad.write_text("timestamp,kwh\n2026-11-01T00:00Z,abc\n")
    with pytest.raises(MeterFileError, match="line 2"):
        read_hourly_csv(bad, T0, 48)
    bad.write_text("timestamp,kwh\n2025-01-01T00:00Z,5\n")
    with pytest.raises(MeterFileError, match="inside the built window"):
        read_hourly_csv(bad, T0, 48)
    bad.write_text("timestamp,kwh\n")
    with pytest.raises(MeterFileError, match="no data rows"):
        read_hourly_csv(bad, T0, 48)
    with pytest.raises(MeterFileError, match="not modelled"):
        buyer(str(window), "Atlantis", str(S / "synthetic_factory_meter_15min.csv"))
    with pytest.raises(SystemExit, match="stopped"):
        main(["buyer", "--window", str(window), "--zone", "Germany", "--meter", str(bad)])


def test_cli_writes_the_report(tmp_path, window, capsys):
    out = tmp_path / "r.json"
    shutil.copy(S / "synthetic_factory_meter_15min.csv", tmp_path / "m.csv")
    main(["buyer", "--window", str(window), "--zone", "France", "--meter", str(tmp_path / "m.csv"), "--out", str(out)])
    assert out.exists() and "buyer footprint report" in capsys.readouterr().out

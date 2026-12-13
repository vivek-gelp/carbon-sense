import json
import shutil
from pathlib import Path

import numpy as np
import pytest

from data.sources.elexon import ZONE, IngestError, chunks, parse, url_for

SAMPLES = Path(__file__).parent / "samples"
START = "2026-11-01T00:00Z"


def test_parses_real_sample_files():
    s = parse(SAMPLES, START, 48)
    assert s.zones == [ZONE] and s.gen.shape == (1, len(s.fuels), 48)
    assert not np.isnan(s.gen).any() and not np.isnan(s.load).any()
    assert 15_000 < s.load.mean() < 50_000                           # Great Britain demand, MW
    assert s.gen[0, s.fuels.index("Nuclear")].mean() > 3000
    assert "Solar" not in s.fuels                                    # behind-the-meter solar is not in this source (published gap)


def test_gas_is_ccgt_plus_ocgt_and_half_hours_become_hourly_means():
    s = parse(SAMPLES, START, 48)
    rows = json.loads((SAMPLES / "elexon_fuelhh_2026-11-01.json").read_text())["data"]
    first = [r["generation"] for r in rows if r["startTime"] in ("2026-11-01T00:00:00Z", "2026-11-01T00:30:00Z") and r["fuelType"] in ("CCGT", "OCGT")]
    assert len(first) == 4
    assert s.gen[0, s.fuels.index("Fossil gas"), 0] == pytest.approx(sum(first) / 2)


def test_pumped_storage_splits_into_charge_and_discharge_and_flows_are_signed():
    s = parse(SAMPLES, START, 48)
    assert (s.charge >= 0).all() and (s.discharge >= 0).all() and s.charge.sum() > 0 and s.discharge.sum() > 0
    assert set(k[1] for k in s.flows) == {"France", "Netherlands", "Belgium", "Norway", "Denmark", "Ireland", "Northern Ireland"}
    assert s.flows[(ZONE, "Norway")].mean() > 0 > s.flows[(ZONE, "Ireland")].mean()      # imports from Norway, exports to Ireland
    net = sum(s.flows.values())
    supply = s.gen[0].sum(axis=0) + s.discharge[0] - s.charge[0] + net
    assert 0.95 < supply.mean() / s.load.mean() < 1.10              # the balance closes to within losses


def test_repeated_rows_across_chunk_files_are_counted_once(tmp_path):
    for f in SAMPLES.glob("*.json"):
        shutil.copy(f, tmp_path / f.name)
        shutil.copy(f, tmp_path / f.name.replace("2026-11-01", "2026-11-08"))
    a, b = parse(SAMPLES, START, 48), parse(tmp_path, START, 48)
    assert np.array_equal(a.gen, b.gen) and np.array_equal(a.load, b.load)


def test_unknown_fuel_type_stops_the_run(tmp_path):
    for f in SAMPLES.glob("*.json"):
        shutil.copy(f, tmp_path / f.name)
    p = tmp_path / "elexon_fuelhh_2026-11-01.json"
    d = json.loads(p.read_text())
    d["data"][0]["fuelType"] = "FUSION"
    p.write_text(json.dumps(d))
    with pytest.raises(IngestError, match="FUSION"):
        parse(tmp_path, START, 48)


def test_missing_or_empty_files_stop_the_run(tmp_path):
    with pytest.raises(IngestError, match="no Elexon raw files"):
        parse(tmp_path, START, 48)
    (tmp_path / "elexon_fuelhh_2026-11-01.json").write_text('{"data": []}')
    (tmp_path / "elexon_demand_2026-11-01.json").write_text('{"data": []}')
    with pytest.raises(IngestError, match="no data rows"):
        parse(tmp_path, START, 48)


def test_chunks_cover_the_window_in_ranges_the_api_accepts():
    c = chunks("2026-11-01T00:00Z", "2026-12-01T00:00Z")
    assert c[0][0] == "2026-10-31" and c[-1][1] == "2026-12-02"
    assert all(a <= b for a, b in c) and len(c) == 5
    assert url_for("fuelhh", "2026-11-01", "2026-11-07").endswith("datasets/FUELHH?settlementDateFrom=2026-11-01&settlementDateTo=2026-11-07&format=json")


def test_clock_change_day_is_fetched_whole_and_parsed_by_utc_time(tmp_path):
    """25 Oct 2026: UK clocks go back, the settlement day has 50 half hours and starts at 23:00 UTC the day before."""
    c = chunks("2026-10-25T00:00Z", "2026-10-26T00:00Z")
    assert c[0][0] <= "2026-10-24" and c[-1][1] >= "2026-10-26"       # the margin covers both local days
    import datetime as dt
    t = dt.datetime(2026, 10, 24, 23, 0, tzinfo=dt.UTC)
    fuel, demand = [], []
    for period in range(1, 51):                                        # 50 periods, 25 hours
        s = t.strftime("%Y-%m-%dT%H:%M:%SZ")
        fuel.append({"startTime": s, "settlementDate": "2026-10-25", "settlementPeriod": period, "fuelType": "CCGT", "generation": 1000 + period})
        demand.append({"startTime": s, "settlementDate": "2026-10-25", "settlementPeriod": period, "initialDemandOutturn": 2000})
        t += dt.timedelta(minutes=30)
    (tmp_path / "elexon_fuelhh_2026-10-24.json").write_text(json.dumps({"data": fuel}))
    (tmp_path / "elexon_demand_2026-10-24.json").write_text(json.dumps({"data": demand}))
    g = parse(tmp_path, "2026-10-24T23:00Z", 25)
    gas = g.gen[0, g.fuels.index("Fossil gas")]
    assert not np.isnan(gas).any() and gas[0] == pytest.approx(1001.5) and gas[24] == pytest.approx(1049.5)
    assert np.all(g.load[0] == 2000)

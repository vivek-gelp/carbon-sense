import json
import shutil
from pathlib import Path

import numpy as np
import pytest

from data.sources.energy_charts import IngestError, parse, url_for

SAMPLES = Path(__file__).parent / "samples"
CODES = ["de", "fr", "ch", "at"]
START = "2026-11-01T00:00Z"


def test_parses_real_sample_files():
    s = parse(SAMPLES, CODES, START, 48)
    assert s.zones == ["Germany", "France", "Switzerland", "Austria"]
    assert s.gen.shape == (4, len(s.fuels), 48)
    de = s.zones.index("Germany")
    assert 30_000 < np.nanmean(s.load[de]) < 90_000                 # German load in MW
    assert np.nansum(s.gen[de, s.fuels.index("Solar")]) > 0
    assert (s.charge >= 0).all() and (s.discharge >= 0).all()


def test_flows_are_mirror_images_between_two_countries():
    s = parse(SAMPLES, CODES, START, 48)
    a, b = s.flows[("Germany", "France")], s.flows[("France", "Germany")]
    assert np.allclose(a, -b, atol=1.0)                              # MW


def test_quarter_hours_become_hourly_means():
    s = parse(SAMPLES, ["de"], START, 48)
    raw = json.loads((SAMPLES / "public_power_de.json").read_text())
    load = next(p for p in raw["production_types"] if p["name"] == "Load")["data"]
    assert s.load[0, 0] == pytest.approx(np.mean(load[:4]))


def test_stops_on_missing_field(tmp_path):
    for f in SAMPLES.glob("*_de.json"):
        shutil.copy(f, tmp_path / f.name)
    bad = json.loads((tmp_path / "public_power_de.json").read_text())
    del bad["production_types"]
    (tmp_path / "public_power_de.json").write_text(json.dumps(bad))
    with pytest.raises(IngestError, match="production_types"):
        parse(tmp_path, ["de"], START, 48)


def test_stops_on_large_negative_generation(tmp_path):
    for f in SAMPLES.glob("*_de.json"):
        shutil.copy(f, tmp_path / f.name)
    bad = json.loads((tmp_path / "public_power_de.json").read_text())
    solar = next(p for p in bad["production_types"] if p["name"] == "Solar")
    solar["data"][5] = -90000
    (tmp_path / "public_power_de.json").write_text(json.dumps(bad))
    with pytest.raises(IngestError, match="negative"):
        parse(tmp_path, ["de"], START, 48)


def test_url():
    assert url_for("cbpf", "de", "a", "b") == "https://api.energy-charts.info/cbpf?country=de&start=a&end=b"


def test_country_the_source_has_no_data_for_is_kept_as_an_empty_zone(tmp_path):
    """The source answers 404 for a country in some windows. That is a gap to publish, not a reason to stop."""
    for f in SAMPLES.glob("*.json"):
        if "_at" not in f.name:
            shutil.copy(f, tmp_path / f.name)
    for kind in ("public_power", "cbpf"):
        (tmp_path / f"{kind}_at.meta.json").write_text(json.dumps({"url": "u", "status": 404}))
    s = parse(tmp_path, CODES, START, 48)
    at = s.zones.index("Austria")
    assert np.isnan(s.gen[at]).all() and np.isnan(s.load[at]).all()
    assert any(src.get("status") == 404 for src in s.sources)
    from layers.balance import build
    b = build(s)
    assert "Austria" in b.boundary and b.stats["Austria"]["status"] == "boundary"


def test_missing_file_without_a_recorded_404_still_stops(tmp_path):
    for f in SAMPLES.glob("*_de.json"):
        shutil.copy(f, tmp_path / f.name)
    with pytest.raises(IngestError, match="unreadable"):
        parse(tmp_path, ["de", "fr"], START, 48)

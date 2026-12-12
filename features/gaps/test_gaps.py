from pathlib import Path

import numpy as np

from data.registry import boundary_vector
from data.sources.energy_charts import parse
from features.gaps import KNOWN_GAPS, _grade, band_runs, register
from layers.balance import build
from layers.emissions import emissions, factors, unobserved_factor
from layers.marginal import marginal
from layers.tracing import trace

SAMPLES = Path(__file__).parents[2] / "data/sources/energy_charts/samples"


def build_register():
    b = build(parse(SAMPLES, ["de", "fr", "ch", "at"], "2026-11-01T00:00Z", 48))
    bv = np.array(boundary_vector(b.boundary))
    tr = {}
    for name, (scale, mode, bscale) in band_runs().items():
        E = emissions(b, "direct", scale)
        tr[name] = trace(b, E, unobserved_factor(b, E, mode), bv * bscale)
    E = emissions(b)
    m = marginal(b, tr["central"], factors(b.fuels), unobserved_factor(b, E, "neutral"), bv)
    return b, register(b, tr["low"], tr["central"], tr["high"], m)


def test_grades():
    assert [_grade(x) for x in (0.05, 0.15, 0.3, 0.5, 0.9)] == list("ABCDE")


def test_every_zone_is_listed_with_a_band_that_contains_the_value():
    b, reg = build_register()
    assert {r["zone"] for r in reg["zones"]} == set(b.stats)
    for r in reg["zones"]:
        if r["status"] == "modelled":
            assert r["low"] <= r["intensity_g_per_kwh"] <= r["high"]
            assert r["confidence_grade"] in "ABCDE"
    assert reg["summary"]["zones_modelled"] == 4


def test_every_assumed_number_is_published_with_its_basis():
    b, reg = build_register()
    names = [a["name"] for a in reg["assumptions"]]
    assert "storage round-trip efficiency" in names
    assert all(f"boundary intensity: {z}" in names for z in b.boundary) and b.boundary
    assert all(a["basis"] for a in reg["assumptions"])
    assert all(g["gap"] and g["closes_with"] for g in KNOWN_GAPS)
    assert reg["known_gaps"] == KNOWN_GAPS and reg["how_to_close_a_gap"]

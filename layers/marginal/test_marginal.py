from pathlib import Path

import numpy as np
import pytest

from conftest import make_state
from data.sources.energy_charts import parse
from layers.balance import build
from layers.emissions import emissions, factors, unobserved_factor
from layers.marginal import learn_shares, marginal, pooled_audit
from layers.tracing import trace
from shared.method import direct_factor

GAS = direct_factor("Fossil gas")
SAMPLES = Path(__file__).parents[2] / "data/sources/energy_charts/samples"


def gas_follows_load(T=96):
    rng = np.random.default_rng(1)
    load = 100 + 20 * np.sin(np.arange(T) / 4) + rng.normal(0, 2, T)
    wind = 30 + 10 * np.cos(np.arange(T) / 7)
    gas = load - wind - 40                                   # coal runs flat at 40, gas does all the following
    return make_state(["A"], ["Fossil hard coal", "Fossil gas", "Wind onshore"],
                      gen=[[np.full(T, 40.0), gas, wind]], load=[load], flows={})


def run(state, boundary=400.0):
    b = build(state)
    E = emissions(b)
    fu = unobserved_factor(b, E, "neutral")
    bv = np.full(len(b.boundary), boundary)
    tr = trace(b, E, fu, bv)
    return b, E, marginal(b, tr, factors(b.fuels), fu, bv)


def test_shares_find_the_plant_that_follows_load():
    b = build(gas_follows_load())
    sh = learn_shares(b)
    assert sh.fuel[0, b.fuels.index("Fossil gas")] == pytest.approx(1.0, abs=1e-6)
    assert sh.fuel[0, b.fuels.index("Fossil hard coal")] == pytest.approx(0.0, abs=1e-6)
    assert sh.fuel[0, b.fuels.index("Wind onshore")] == 0          # wind and solar never respond
    assert sh.identity[0] == pytest.approx(1.0)


def test_marginal_rate_is_the_gas_factor_not_the_average():
    b, E, m = run(gas_follows_load())
    average = E.sum() / b.total_gen.sum()
    assert np.median(m.up[0]) == pytest.approx(GAS, rel=1e-6)
    assert np.median(m.down[0]) == pytest.approx(GAS, rel=1e-6)
    assert abs(average - GAS) > 50                                  # the two questions have different answers


def test_importing_zone_inherits_its_neighbours_marginal_rate():
    """B has only wind; every change in its need is met by imports from A, where gas follows."""
    T = 96
    a = gas_follows_load(T)
    loadB = 50 + 10 * np.sin(np.arange(T) / 3)
    flow = loadB - 20
    s = make_state(["A", "B"], a.fuels,
                   gen=[[a.gen[0, 0], a.gen[0, 1] + flow, a.gen[0, 2]], [np.zeros(T), np.zeros(T), np.full(T, 20.0)]],
                   load=[a.load[0], loadB], flows={("A", "B"): -flow, ("B", "A"): flow})
    b, _, m = run(s)
    assert np.median(m.up[b.zones.index("B")]) == pytest.approx(GAS, rel=0.02)


def test_real_sample_rates_are_physical_and_shares_close():
    s = parse(SAMPLES, ["de", "fr", "ch", "at"], "2026-11-01T00:00Z", 48)
    b, E, m = run(s)
    assert np.allclose(m.shares.identity, 1.0, atol=1e-6)
    top = max(direct_factor(k) for k in b.fuels) * 1.01
    for x in (m.up, m.down, m.up_immediate, m.storage_value):
        assert np.isfinite(x).all() and x.min() >= 0 and x.max() <= max(top, 700)
    assert (m.up_immediate <= m.up + 1e-6).all()                    # stored energy never has negative carbon value


def test_pooled_audit_recovers_a_known_displacement():
    """Wind displaces gas one for one, so the audit must return the gas factor."""
    b = build(gas_follows_load(240))
    rows = pooled_audit(b, emissions(b), horizons=(1, 6))
    assert rows[0]["horizon_hours"] == 1
    assert rows[0]["avoided_g_per_kwh_vre"] == pytest.approx(GAS, rel=1e-3)
    assert rows[0]["induced_g_per_kwh_load"] == pytest.approx(GAS, rel=1e-3)

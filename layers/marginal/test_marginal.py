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


def setup_real():
    from layers.marginal import large_action
    s = parse(SAMPLES, ["de", "fr", "ch", "at"], "2026-11-01T00:00Z", 48)
    b = build(s)
    E = emissions(b)
    fu = unobserved_factor(b, E, "neutral")
    bv = np.full(len(b.boundary), 400.0)
    tr = trace(b, E, fu, bv)
    m = marginal(b, tr, factors(b.fuels), fu, bv)
    return lambda zone, d: large_action(b, tr, m, factors(b.fuels), fu, bv, zone, d), b, m


def test_small_action_equals_rate_times_quantity():
    run_action, b, m = setup_real()
    de = b.zones.index("Germany")
    r = run_action("Germany", np.full(48, 1.0))                    # 1 MW more need, every hour
    assert r["kg"] == pytest.approx(m.up[de].sum(), rel=2e-3)
    assert r["rate_times_quantity_kg"] == pytest.approx(m.up[de].sum())
    down = run_action("Germany", np.full(48, -1.0))
    assert down["kg"] == pytest.approx(-m.down[de].sum(), rel=0.03)   # stored energy is valued with the up-run's carbon value


def test_large_action_runs_into_limits_and_differs_from_the_rate():
    run_action, b, m = setup_real()
    big = run_action("Germany", np.full(48, 15_000.0))             # a quarter of German demand
    small = run_action("Germany", np.full(48, 1.0))
    assert big["share_redirected_by_limits"] > 0.05 and small["share_redirected_by_limits"] < 1e-6
    assert abs(big["kg"] - big["rate_times_quantity_kg"]) / big["rate_times_quantity_kg"] > 0.01
    assert np.isfinite(big["kg_per_hour"]).all() and (big["kg_per_hour"] >= 0).all()
    assert big["g_per_kwh"] < max(direct_factor(k) for k in b.fuels) * 1.01


def test_large_action_by_hand_gas_fills_up_then_coal():
    """Gas follows load but can only rise 5 MW more; coal takes the rest of a 20 MW action."""
    from conftest import make_state
    from layers.marginal import large_action
    T = 200
    rng = np.random.default_rng(3)
    load = 100 + rng.uniform(0, 20, T)
    load[0] = 115.0
    gas = load - 70                                                # 30..50
    coal = np.full(T, 70.0)
    coal[1:60] += np.linspace(0, 30, 59) * 0                       # coal flat in history...
    s = make_state(["A"], ["Fossil hard coal", "Fossil gas"], gen=[[coal, gas]], load=[load], flows={})
    b = build(s)
    E = emissions(b)
    fu = unobserved_factor(b, E, "neutral")
    tr = trace(b, E, fu, np.zeros(0))
    m = marginal(b, tr, factors(b.fuels), fu, np.zeros(0))
    d = np.zeros(T)
    d[0] = 1.0
    one = large_action(b, tr, m, factors(b.fuels), fu, np.zeros(0), "A", d)
    assert one["kg"] == pytest.approx(GAS, rel=1e-6)               # small: all gas
    d[0] = 20.0
    big = large_action(b, tr, m, factors(b.fuels), fu, np.zeros(0), "A", d)
    assert big["share_redirected_by_limits"] > 0.5                 # gas headroom at hour 0 is under 5 MW of the 20
    assert big["share_beyond_known_headroom"] > 0                  # coal never moved in history: flagged, not hidden


def test_large_action_storage_is_capped_and_uncapped_parts_are_reported():
    """Austria's response is mostly storage. A huge action must not put more on storage than storage ever delivered,
    and whatever lands on components without a cap is reported, not hidden."""
    from layers.marginal import _headroom
    run_action, b, m = setup_real()
    ch = b.zones.index("Austria")
    up, down = _headroom(b, "up")[2], _headroom(b, "down")[2]
    sto = np.nan_to_num(b.discharge) - np.nan_to_num(b.charge)
    assert up.shape == sto.shape and (up >= 0).all() and (down >= 0).all()
    assert np.allclose(up[ch], sto[ch].max() - sto[ch]) and np.allclose(down[ch], sto[ch] - sto[ch].min())
    assert m.shares.storage[ch] > 0.3                               # storage is most of the Austrian response
    small, big = run_action("Austria", np.full(48, 1.0)), run_action("Austria", np.full(48, 8_000.0))
    assert big["share_redirected_by_limits"] > small["share_redirected_by_limits"] + 0.2
    assert big["share_beyond_known_headroom"] > 0.1                 # 8,000 MW is beyond anything Austria showed: flagged
    assert 0 < small["share_on_uncapped_components"] < big["share_on_uncapped_components"] < 1
    assert small["kg"] == pytest.approx(m.up[ch].sum(), rel=0.03)   # equal to the rate except the hour storage is at its maximum
    assert np.isfinite(big["kg"]) and big["kg"] > 0


def test_large_action_storage_cap_by_hand():
    """One zone: load met by flat coal plus storage that discharges 0..10 MW. Storage learned share is 1, its
    largest discharge is 10 MW. At an hour where it gives 4 MW, a 20 MW action can put only 6 MW on storage."""
    from conftest import make_state
    from layers.marginal import _headroom
    T = 100
    dis = np.tile([0.0, 4.0, 10.0, 6.0], T // 4)
    s = make_state(["A"], ["Fossil hard coal"], gen=[[np.full(T, 50.0)]], load=[50.0 + dis], flows={})
    s.discharge[0] = dis
    b = build(s)
    cap = _headroom(b, "up")[2]
    assert cap[0, 1] == pytest.approx(6.0) and cap[0, 2] == pytest.approx(0.0)

import numpy as np
import pytest

from conftest import make_state
from layers.balance import build
from layers.emissions import emissions, unobserved_factor
from layers.tracing import ConservationError, origin_shares, trace
from shared.method import direct_factor

COAL = direct_factor("Fossil hard coal")
GAS = direct_factor("Fossil gas")


def run(state, boundary=None, eff=0.75, origin=False, spin_up=False):
    b = build(state)
    E = emissions(b)
    bi = np.zeros(len(b.boundary)) if boundary is None else np.asarray(boundary, dtype=float)
    return b, trace(b, E, unobserved_factor(b, E, "neutral"), bi, efficiency=eff, with_origin=origin, spin_up=spin_up)


def test_two_zones_by_hand(two_zones):
    """B consumes 60 MWh of wind and 40 MWh of A's coal power: 0.4 x coal factor."""
    b, tr = run(two_zones, origin=True)
    assert tr.intensity[0, 0] == pytest.approx(COAL)
    assert tr.intensity[1, 0] == pytest.approx(0.4 * COAL)
    assert tr.max_residual < 1e-12
    assert origin_shares(b, tr)["B"] == {"B": 0.6, "A": 0.4}


def test_transit_through_a_middle_zone():
    """A (coal) -> B (no plants, passes half on) -> C (wind). C's imports carry A's intensity through B."""
    s = make_state(["A", "B", "C"], ["Fossil hard coal", "Wind onshore"],
                   gen=[[[110.0], [0.0]], [[0.0], [0.0]], [[0.0], [50.0]]], load=[[10.0], [50.0], [100.0]],
                   flows={("A", "B"): [-100.0], ("B", "A"): [100.0], ("B", "C"): [-50.0], ("C", "B"): [50.0]})
    _, tr = run(s)
    assert np.allclose(tr.intensity[:, 0], [COAL, COAL, 0.5 * COAL])


def test_storage_carries_carbon_with_losses():
    """Hour 0: charge 100 MWh from a 300 g grid. Hour 1: discharge 85 MWh (85% efficiency) -> 30 kg / 85 kWh = 353 g."""
    mix = 300.0 / GAS                                             # share of gas giving a 300 g/kWh grid
    s = make_state(["A"], ["Fossil gas", "Wind onshore"],
                   gen=[[[200 * mix, 0.0], [200 * (1 - mix), 0.0]]], load=[[100.0, 85.0]], flows={},
                   charge=[[100.0, 0.0]], discharge=[[0.0, 85.0]])
    _, tr = run(s, eff=0.85)
    assert tr.intensity[0, 0] == pytest.approx(300.0)
    assert tr.discharge_intensity[0, 1] == pytest.approx(30000 / 85)      # 352.9 g/kWh
    assert tr.intensity[0, 1] == pytest.approx(30000 / 85)
    assert tr.carbon_in_kg == pytest.approx(tr.carbon_assigned_kg + tr.stock_change_kg)


def test_natural_inflow_is_carbon_free():
    s = make_state(["A"], ["Fossil gas"], gen=[[[50.0]]], load=[[100.0]], flows={}, discharge=[[50.0]])
    _, tr = run(s)
    assert tr.discharge_intensity[0, 0] == 0
    assert tr.intensity[0, 0] == pytest.approx(GAS / 2)


def test_boundary_imports_carry_the_assumed_intensity():
    gen = np.full((2, 1, 10), 50.0)
    gen[1, 0, 1:] = np.nan
    s = make_state(["A", "B"], ["Wind onshore"], gen=gen, load=np.full((2, 10), 100.0),
                   flows={("A", "B"): np.full(10, 50.0), ("B", "A"): np.full(10, -50.0)})
    _, tr = run(s, boundary=[600.0])
    assert np.allclose(tr.intensity[0], 300.0)


def test_conservation_on_real_sample():
    from pathlib import Path

    from data.sources.energy_charts import parse
    samples = Path(__file__).parents[2] / "data/sources/energy_charts/samples"
    s = parse(samples, ["de", "fr", "ch", "at"], "2026-11-01T00:00Z", 48)
    b = build(s)
    E = emissions(b)
    tr = trace(b, E, unobserved_factor(b, E, "neutral"), np.full(len(b.boundary), 400.0), with_origin=True)
    assert tr.max_residual < 1e-9
    assert tr.carbon_in_kg == pytest.approx(tr.carbon_assigned_kg + tr.stock_change_kg, rel=1e-9)
    assert np.allclose(tr.origin.sum(axis=1), b.consumption.sum(axis=1), rtol=1e-9)
    fr, de = b.zones.index("France"), b.zones.index("Germany")
    assert tr.intensity[fr].mean() < 120 < tr.intensity[de].mean()        # nuclear France well below Germany


def test_run_stops_when_carbon_does_not_balance(two_zones, monkeypatch):
    import layers.tracing as lt
    b = build(two_zones)
    E = emissions(b)
    monkeypatch.setattr(lt, "_matrix", lambda bal, t, inflow: np.diag(inflow))    # break the import coupling
    with pytest.raises(ConservationError):
        lt.trace(b, E, unobserved_factor(b, E, "neutral"), np.zeros(0), spin_up=False)

import numpy as np

from conftest import make_state
from layers.balance import build


def test_balance_closes_and_nothing_is_unobserved(two_zones):
    b = build(two_zones)
    assert b.zones == ["A", "B"] and b.boundary == []
    assert np.allclose(b.unobserved, 0)
    assert np.allclose(b.consumption[:, 0], [60, 100])
    assert b.imports[1, 0, 0] == 40 and b.imports[0, 1, 0] == 0


def test_shortfall_becomes_unobserved_generation():
    s = make_state(["A"], ["Fossil gas"], gen=[[[70.0, 70.0]]], load=[[100.0, 60.0]], flows={})
    b = build(s)
    assert np.allclose(b.unobserved[0], [30, 0])                 # only a shortfall is filled, never a surplus removed
    assert np.allclose(b.consumption[0], [100, 70])
    assert b.stats["A"]["unobserved_share"] == round(30 / 170, 4)


def test_zone_with_too_little_data_becomes_boundary():
    gen = np.full((2, 1, 10), 50.0)
    gen[1, 0, 2:] = np.nan                                       # B reports 2 of 10 hours
    s = make_state(["A", "B"], ["Fossil gas"], gen=gen, load=np.full((2, 10), 60.0),
                   flows={("A", "B"): np.full(10, 10.0), ("B", "A"): np.full(10, -10.0)})
    b = build(s)
    assert b.zones == ["A"] and b.boundary == ["B"]
    assert b.stats["B"]["status"] == "boundary" and "20%" in b.stats["B"]["reason"]
    assert np.allclose(b.ext_imports[0, 0], 10)

import numpy as np

from shared.method import CONVENTIONS, METHOD_VERSION, content_hash, lifecycle_factor


def test_version_and_conventions():
    assert METHOD_VERSION.startswith("carbon-method/")
    assert list(CONVENTIONS) == [f"C{i}" for i in range(1, 11)]


def test_hash_is_stable_and_sensitive():
    a = {"x": np.array([1.0, 2.0]), "y": "z"}
    assert content_hash(a) == content_hash({"y": "z", "x": np.array([1.0, 2.0])})
    assert content_hash(a) != content_hash({"x": np.array([1.0, 2.1]), "y": "z"})


def test_lifecycle_is_never_below_direct():
    from shared.method import FUEL_DEFAULTS, direct_factor
    for k in FUEL_DEFAULTS:
        assert lifecycle_factor(k) >= direct_factor(k)
    assert lifecycle_factor("Solar") > 0


def test_merge_states_one_zone_one_source():
    from conftest import make_state
    from shared.method import merge_states
    base = make_state(["A", "B"], ["Fossil gas"], gen=[[[1.0, 1.0]], [[2.0, 2.0]]], load=[[1.0, 1.0], [2.0, 2.0]],
                      flows={("A", "B"): [0.5, 0.5], ("B", "A"): [-0.5, -0.5]})
    other = make_state(["B"], ["Nuclear"], gen=[[[9.0, 9.0]]], load=[[8.0, 8.0]], flows={("B", "A"): [-1.0, -1.0]})
    m = merge_states(base, other)
    assert m.zones == ["A", "B"] and m.fuels == ["Fossil gas", "Nuclear"]
    assert m.gen[1, 1].tolist() == [9.0, 9.0] and np.isnan(m.gen[1, 0]).all()        # B's old gas data is gone
    assert m.load[1].tolist() == [8.0, 8.0] and m.flows[("B", "A")].tolist() == [-1.0, -1.0]
    assert m.flows[("A", "B")].tolist() == [0.5, 0.5]                                # A keeps its own report

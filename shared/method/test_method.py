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

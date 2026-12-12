import numpy as np
import pytest

from layers.balance import build
from layers.emissions import emissions, factors, unobserved_factor
from shared.method import direct_factor


def test_default_factor_comes_from_fuel_carbon_and_efficiency():
    assert direct_factor("Fossil hard coal") == pytest.approx(3.6 * 94.6 / 0.39)
    assert direct_factor("Fossil gas") == pytest.approx(3.6 * 56.1 / 0.50)
    assert direct_factor("Solar") == 0 and direct_factor("Nuclear") == 0


def test_emissions_and_lifecycle(two_zones):
    b = build(two_zones)
    E = emissions(b)
    assert E[0, 0] == pytest.approx(100 * direct_factor("Fossil hard coal")) and E[1, 0] == 0
    assert emissions(b, "lifecycle")[1, 0] == pytest.approx(60 * 11)       # wind has lifecycle emissions only
    assert np.allclose(factors(b.fuels, "direct"), [direct_factor("Fossil hard coal"), 0])


def test_unobserved_factor_modes(two_zones):
    b = build(two_zones)
    E = emissions(b)
    coal = direct_factor("Fossil hard coal")
    assert np.allclose(unobserved_factor(b, E, "zero"), 0)
    assert np.allclose(unobserved_factor(b, E, "neutral")[:, 0], [coal, 0])
    assert np.allclose(unobserved_factor(b, E, "fossil")[:, 0], [coal, coal])   # B has no fossil plant: system fossil mix

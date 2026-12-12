import numpy as np
import pytest

from features.impact import LargeActionError, check_small, load_shift_saving, plant_saving, storage_saving


def test_plant_saving_follows_the_marginal_rate_hour_by_hour():
    s = plant_saving(np.array([100.0, 100.0]), np.array([800.0, 0.0]))
    assert s["saving_kg"] == pytest.approx(80.0)                    # the second hour displaced nothing (surplus hour)
    assert s["saving_g_per_kwh"] == pytest.approx(400.0)


def test_plant_own_emissions_are_subtracted():
    assert plant_saving(np.array([100.0]), np.array([800.0]), own_emissions_g=np.array([30000.0]))["saving_kg"] == pytest.approx(50.0)


def test_battery_saves_when_it_moves_clean_hours_to_dirty_hours():
    """Charge 100 kWh at 50 g, discharge 85 kWh at 800 g: 68 kg displaced minus 5 kg caused = 63 kg saved."""
    mer = np.array([50.0, 800.0])
    assert storage_saving(np.array([100.0, 0.0]), np.array([0.0, 85.0]), mer)["saving_kg"] == pytest.approx(63.0)


def test_battery_adds_emissions_when_it_does_the_opposite():
    """Charge 100 kWh at 800 g, discharge 85 kWh at 50 g: price arbitrage that raises emissions by 75.75 kg."""
    mer = np.array([800.0, 50.0])
    assert storage_saving(np.array([100.0, 0.0]), np.array([0.0, 85.0]), mer)["saving_kg"] == pytest.approx(-75.75)


def test_load_shift():
    assert load_shift_saving(10.0, 700.0, 100.0) == pytest.approx(6.0)


def test_large_actions_are_refused():
    check_small(np.array([5.0]), np.array([1000.0]))
    with pytest.raises(LargeActionError):
        check_small(np.array([50.0]), np.array([1000.0]))

import numpy as np
import pytest

from features.footprint import at_meter, footprint, match_hourly, residual_mix


def test_losses_raise_intensity_at_the_meter():
    assert at_meter(np.array([450.0]), 0.10)[0] == pytest.approx(500.0)
    with pytest.raises(ValueError):
        at_meter(np.array([450.0]), 1.0)


def test_matching_never_exceeds_consumption_generation_or_delivery():
    m = match_hourly(np.array([10.0, 10.0, 10.0]), np.array([4.0, 20.0, 20.0]), np.array([9.0, 9.0, 3.0]))
    assert m.tolist() == [4.0, 9.0, 3.0]


def test_residual_mix_is_dirtier_once_green_claims_are_removed():
    r = residual_mix(np.array([400.0]), np.array([100.0]), np.array([20.0]))
    assert r[0] == pytest.approx(500.0)                             # 40 kg over the 80 kWh nobody claimed
    with pytest.raises(ValueError):
        residual_mix(np.array([400.0]), np.array([100.0]), np.array([100.0]))


def test_same_meter_three_rulebooks():
    """A factory running at night on a solar contract: annual certificates make it 'zero', hourly matching does not."""
    use = np.array([0.0, 100.0])                                    # kWh: day, night
    grid = np.array([200.0, 700.0])                                 # g/kWh
    solar = np.array([100.0, 0.0])
    f = footprint(use, grid, annual_factor=450.0, annual_certificates_kwh=100.0,
                  matched_kwh=match_hourly(use, solar), residual_at_meter=grid)
    assert f["annual_kg"] == 0.0
    assert f["hourly_location_kg"] == pytest.approx(70.0)
    assert f["hourly_market_kg"] == pytest.approx(70.0) and f["matched_share"] == 0.0

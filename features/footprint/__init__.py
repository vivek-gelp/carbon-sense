"""M5 and M6: a consumer's footprint from hourly meter data, under several rulebooks side by side."""
from __future__ import annotations

import numpy as np

ENABLED = True


def at_meter(zone_intensity: np.ndarray, technical_loss_share: float) -> np.ndarray:
    """M5. g/kWh at the consumer's meter. Use 0 when the zone intensity already includes network losses
    and the meter reading is to be compared at grid level."""
    if not 0 <= technical_loss_share < 1:
        raise ValueError("technical_loss_share must be in [0, 1)")
    return zone_intensity / (1.0 - technical_loss_share)


def match_hourly(consumption_kwh: np.ndarray, plant_generation_kwh: np.ndarray,
                 origin_limit_kwh: np.ndarray | None = None) -> np.ndarray:
    """kWh of a contract or certificate that can be matched each hour: never more than was consumed,
    than the plant generated, or (M8) than physically reached the consumer's zone from the plant's zone."""
    m = np.minimum(consumption_kwh, plant_generation_kwh)
    return np.minimum(m, origin_limit_kwh) if origin_limit_kwh is not None else m


def residual_mix(zone_intensity: np.ndarray, zone_energy: np.ndarray, claimed_energy: np.ndarray,
                 claimed_intensity: np.ndarray | float = 0.0) -> np.ndarray:
    """M6. Intensity left for everyone without a claim once claimed power is removed from the pool."""
    rest = zone_energy - claimed_energy
    if np.any(rest <= 0):
        raise ValueError("claims exceed the zone's energy in at least one hour")
    return (zone_intensity * zone_energy - claimed_intensity * claimed_energy) / rest


def footprint(consumption_kwh: np.ndarray, intensity_at_meter: np.ndarray, annual_factor: float | None = None,
              matched_kwh: np.ndarray | None = None, matched_intensity: float = 0.0,
              residual_at_meter: np.ndarray | None = None, annual_certificates_kwh: float = 0.0) -> dict:
    """Three answers for the same meter data, in kg CO2:
    - annual: one yearly factor, annual certificates netted by volume (today's common practice)
    - hourly_location: every hour at the grid's intensity that hour (physical)
    - hourly_market: matched hours at the certificate's intensity, the rest at the residual mix
    """
    q = np.asarray(consumption_kwh, dtype=float)
    total = float(q.sum())
    out = {"consumption_kwh": total}
    loc = float((q * intensity_at_meter).sum()) / 1000.0
    out["hourly_location_kg"] = loc
    out["hourly_location_g_per_kwh"] = loc * 1000.0 / total if total else 0.0
    if annual_factor is not None:
        out["annual_kg"] = max(total - annual_certificates_kwh, 0.0) * annual_factor / 1000.0
    if matched_kwh is not None:
        m = np.minimum(np.asarray(matched_kwh, dtype=float), q)
        res = residual_at_meter if residual_at_meter is not None else intensity_at_meter
        out["hourly_market_kg"] = float((m * matched_intensity + (q - m) * res).sum()) / 1000.0
        out["matched_share"] = float(m.sum() / total) if total else 0.0
    return out

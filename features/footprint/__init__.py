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


def buyer_report(consumption_kwh: np.ndarray, intensity: np.ndarray, low: np.ndarray, high: np.ndarray,
                 contract_generation_kwh: np.ndarray | None = None, annual_certificates_kwh: float = 0.0,
                 technical_loss_share: float = 0.0) -> dict:
    """One buyer, one window, hourly arrays of equal length. Three rulebooks side by side, with the range
    the data supports and where in the day the emissions sit. Hours with no meter reading (NaN) are left out
    and counted."""
    q = np.asarray(consumption_kwh, dtype=float)
    ok = ~np.isnan(q)
    if not ok.any():
        raise ValueError("no meter readings inside the window")
    if np.any(q[ok] < 0):
        raise ValueError("negative consumption; net-metered export must be reported separately")
    q = np.where(ok, q, 0.0)
    c, lo, hi = (at_meter(np.asarray(x, dtype=float), technical_loss_share) for x in (intensity, low, high))
    total = float(q.sum())
    window_factor = float(c[ok].mean())                       # what a single average factor for the period would be
    matched = match_hourly(q, np.nan_to_num(np.asarray(contract_generation_kwh, dtype=float))) if contract_generation_kwh is not None else None
    f = footprint(q, c, annual_factor=window_factor, annual_certificates_kwh=annual_certificates_kwh, matched_kwh=matched)
    order = np.argsort(c)
    cum = np.cumsum(q[order]) / total if total else np.zeros_like(q)
    cleanest_half = float((q[order] * c[order])[cum <= 0.5].sum()) / 1000.0
    out = {
        "consumption_kwh": total, "hours_with_readings": int(ok.sum()), "hours_missing": int((~ok).sum()),
        "hourly_location_kg": f["hourly_location_kg"], "hourly_location_g_per_kwh": f["hourly_location_g_per_kwh"],
        "range_kg": [float((q * lo).sum()) / 1000.0, float((q * hi).sum()) / 1000.0],
        "average_factor_g_per_kwh": window_factor, "average_factor_kg": total * window_factor / 1000.0,
        "annual_rulebook_kg": f["annual_kg"],
        "timing_effect_kg": f["hourly_location_kg"] - total * window_factor / 1000.0,
        "share_of_emissions_in_cleanest_half_of_consumption": cleanest_half / f["hourly_location_kg"] if f["hourly_location_kg"] else 0.0,
    }
    if matched is not None:
        out.update({"hourly_matched_kg": f["hourly_market_kg"], "matched_share": f["matched_share"],
                    "contract_generation_kwh": float(np.nansum(contract_generation_kwh)),
                    "volume_matched_share": min(float(np.nansum(contract_generation_kwh)) / total, 1.0) if total else 0.0})
    return out

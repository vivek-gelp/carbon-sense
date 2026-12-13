"""M10: what an action changed (impact ledger). Never netted against a footprint (C10)."""
from __future__ import annotations

import numpy as np

ENABLED = True
LARGE_ACTION_SHARE = 0.01  # C8


class LargeActionError(ValueError):
    """The action is too big for a marginal rate; it needs a with/without run (C8)."""


def check_small(action_mw: np.ndarray, zone_consumption_mw: np.ndarray) -> None:
    if np.any(np.abs(action_mw) > LARGE_ACTION_SHARE * zone_consumption_mw):
        raise LargeActionError("action exceeds 1% of zone demand in at least one hour; use the with/without run (services/jobs/large_action)")


def plant_saving(generation_kwh: np.ndarray, mer_up: np.ndarray, own_emissions_g: np.ndarray | float = 0.0) -> dict:
    """Without the plant, others would have had to produce its output: generation x MER-up, minus its own emissions."""
    saved = generation_kwh * mer_up - own_emissions_g
    g = float(np.sum(generation_kwh))
    return {"saving_kg": float(saved.sum()) / 1000.0, "generation_kwh": g,
            "saving_g_per_kwh": float(saved.sum()) / g if g else 0.0}


def storage_saving(charge_kwh: np.ndarray, discharge_kwh: np.ndarray, mer_up: np.ndarray) -> dict:
    """Discharge displaces the marginal rate then; charging causes the marginal rate then. Can be negative."""
    saved = float((discharge_kwh * mer_up).sum() - (charge_kwh * mer_up).sum())
    return {"saving_kg": saved / 1000.0, "charged_kwh": float(charge_kwh.sum()), "discharged_kwh": float(discharge_kwh.sum())}


def load_shift_saving(kwh: float, mer_down_from: float, mer_up_to: float) -> float:
    """kg saved by moving kwh from one hour (grid backs down) to another (grid steps up)."""
    return kwh * (mer_down_from - mer_up_to) / 1000.0


def impact_statement(mer_up: np.ndarray, zone_consumption_mw: np.ndarray, average_intensity: np.ndarray,
                     generation_kwh: np.ndarray | None = None, charge_kwh: np.ndarray | None = None,
                     discharge_kwh: np.ndarray | None = None, own_emissions_g: np.ndarray | float = 0.0) -> dict:
    """An impact statement for a plant (generation) and/or a storage unit (charge, discharge) over one window.
    Hours with no reading count as zero and are reported. Refuses actions too large for a marginal rate (C8)."""
    def clean(x):
        x = np.asarray(x, dtype=float)
        return np.nan_to_num(x), int(np.isnan(x).sum())
    out = {"kind": "impact statement (not a tradable credit; never netted against a footprint)"}
    if generation_kwh is not None:
        g, missing = clean(generation_kwh)
        if np.any(g < 0):
            raise ValueError("negative generation")
        check_small(g / 1000.0, zone_consumption_mw)
        s = plant_saving(g, mer_up, own_emissions_g)
        naive = float((g * average_intensity).sum()) / 1000.0
        out["plant"] = {**s, "hours_missing": missing, "by_average_grid_factor_kg": naive,
                        "difference_from_average_method_kg": s["saving_kg"] - naive}
    if charge_kwh is not None or discharge_kwh is not None:
        ch, m1 = clean(charge_kwh if charge_kwh is not None else np.zeros_like(mer_up))
        dis, m2 = clean(discharge_kwh if discharge_kwh is not None else np.zeros_like(mer_up))
        check_small((dis - ch) / 1000.0, zone_consumption_mw)
        s = storage_saving(ch, dis, mer_up)
        out["storage"] = {**s, "hours_missing": max(m1, m2),
                          "round_trip_efficiency": float(dis.sum() / ch.sum()) if ch.sum() else None}
    if len(out) == 1:
        raise ValueError("give generation, or charge and discharge")
    return out


def needs_with_without_run(action_mw: np.ndarray, zone_consumption_mw: np.ndarray) -> bool:
    """True when the action is above 1% of zone demand in any hour (C8): use the with/without run."""
    return bool(np.any(np.abs(np.nan_to_num(action_mw)) > LARGE_ACTION_SHARE * zone_consumption_mw))

"""M10: what an action changed (impact ledger). Never netted against a footprint (C10)."""
from __future__ import annotations

import numpy as np

ENABLED = True
LARGE_ACTION_SHARE = 0.01  # C8


class LargeActionError(ValueError):
    """The action is too big for a marginal rate; it needs a with/without run (C8)."""


def check_small(action_mw: np.ndarray, zone_consumption_mw: np.ndarray) -> None:
    if np.any(np.abs(action_mw) > LARGE_ACTION_SHARE * zone_consumption_mw):
        raise LargeActionError("action exceeds 1% of zone demand in at least one hour; run the grid with and without it")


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

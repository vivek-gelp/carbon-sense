"""M2 plant emissions. v1.0 uses fuel-default factors per zone and fuel (tier D);
unit-level measured factors and part-load curves replace them where data exists (roadmap)."""
from __future__ import annotations

import numpy as np

from layers.balance import Balance
from shared.method import direct_factor, lifecycle_factor


def factors(fuels: list[str], basis: str = "direct") -> np.ndarray:
    """g CO2 per kWh for each fuel, in the order given."""
    f = direct_factor if basis == "direct" else lifecycle_factor
    return np.array([f(k) for k in fuels], dtype=float)


def emissions(bal: Balance, basis: str = "direct", scale: float = 1.0) -> np.ndarray:
    """(Z, T) emissions in kg per hour (MW x g/kWh = kg/h)."""
    return np.einsum("zkt,k->zt", bal.gen, factors(bal.fuels, basis) * scale)


def fossil_generation(bal: Balance) -> np.ndarray:
    mask = factors(bal.fuels, "direct") > 0
    return bal.gen[:, mask, :].sum(axis=1)


def unobserved_factor(bal: Balance, E: np.ndarray, mode: str) -> np.ndarray:
    """(Z, T) g/kWh assigned to unobserved generation. mode: 'zero', 'neutral' (C5) or 'fossil'."""
    if mode == "zero":
        return np.zeros_like(E)
    G = bal.total_gen
    zone_mean = E.sum(axis=1) / np.maximum(G.sum(axis=1), 1e-9)
    neutral = np.where(G > 1e-6, E / np.maximum(G, 1e-9), zone_mean[:, None])
    if mode == "neutral":
        return neutral
    if mode == "fossil":
        F = fossil_generation(bal)
        system = E.sum(axis=0) / np.maximum(F.sum(axis=0), 1e-9)
        return np.where(F > 1e-6, E / np.maximum(F, 1e-9), np.maximum(neutral, system[None, :]))
    raise ValueError(mode)

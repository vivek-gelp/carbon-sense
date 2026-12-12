"""M3 flow tracing across zones, M4 storage carbon account, M7 conservation test, M8 origin matrix."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from layers.balance import Balance
from shared.method import STORAGE_EFFICIENCY

TOLERANCE = 1e-9


class ConservationError(RuntimeError):
    """Carbon in != carbon out. The run stops: a result that does not conserve is never published."""


@dataclass
class Trace:
    intensity: np.ndarray            # (Z, T) g/kWh of every kWh leaving the zone's pool
    discharge_intensity: np.ndarray  # (Z, T) g/kWh of storage discharge
    stock_energy: np.ndarray         # (Z, T) deliverable MWh in storage at the start of the hour
    release_share: np.ndarray        # (Z, T) share of the stock discharged in the hour
    max_residual: float              # worst relative conservation error over all hours
    carbon_in_kg: float
    carbon_assigned_kg: float
    stock_change_kg: float
    origin: np.ndarray | None        # (Z, Z + B) MWh consumed in z that originated in column zone


def _matrix(bal: Balance, t: int, inflow: np.ndarray) -> np.ndarray:
    return np.diag(np.where(inflow > 0, inflow, 1.0)) - bal.imports[:, :, t]


def trace(bal: Balance, E: np.ndarray, f_unobserved: np.ndarray, boundary_intensity: np.ndarray,
          efficiency: float = STORAGE_EFFICIENCY, with_origin: bool = False, spin_up: bool = True) -> Trace:
    """E: (Z, T) kg/h. f_unobserved: (Z, T) g/kWh. boundary_intensity: (B,) g/kWh."""
    Z, T = E.shape
    inflow_all = bal.inflow
    ext_carbon = np.einsum("zbt,b->zt", bal.ext_imports, boundary_intensity)

    def run(S, K, record_origin):
        c, kd, Ss, rs = np.zeros((Z, T)), np.zeros((Z, T)), np.zeros((Z, T)), np.zeros((Z, T))
        origin = np.zeros((Z, Z + len(bal.boundary))) if record_origin else None
        worst = cin_tot = cout_tot = 0.0
        K_start = K.sum()
        for t in range(T):
            dis, ch = bal.discharge[:, t], bal.charge[:, t]
            S = S + np.clip(dis - S, 0, None)                 # natural inflow tops the stock up at zero carbon
            k = np.where(S > 0, K / np.maximum(S, 1e-12), 0.0)
            Ss[:, t], kd[:, t] = S, k
            rs[:, t] = np.where(S > 0, dis / np.maximum(S, 1e-12), 0.0)
            A = _matrix(bal, t, inflow_all[:, t])
            b = E[:, t] + bal.unobserved[:, t] * f_unobserved[:, t] + dis * k + ext_carbon[:, t]
            ct = np.linalg.solve(A, b)
            c[:, t] = ct
            cin = b.sum()
            cout = (ct * (bal.consumption[:, t] + ch + bal.ext_exports[:, t])).sum()
            worst = max(worst, abs(cin - cout) / max(cin, 1.0))
            cin_tot += (E[:, t] + bal.unobserved[:, t] * f_unobserved[:, t] + ext_carbon[:, t]).sum()
            cout_tot += (ct * (bal.consumption[:, t] + bal.ext_exports[:, t])).sum()
            if record_origin:
                local = bal.total_gen[:, t] + bal.unobserved[:, t] + dis
                Tm = np.linalg.solve(A, np.column_stack([np.diag(local), bal.ext_imports[:, :, t]]))
                origin += Tm * bal.consumption[:, t][:, None]
            K = K - k * dis + ct * ch
            S = S - dis + efficiency * ch
        return c, kd, Ss, rs, S, K, worst, cin_tot, cout_tot, K.sum() - K_start, origin

    S0, K0 = np.zeros(Z), np.zeros(Z)
    if spin_up:                                              # first pass only sets the opening stock
        *_x, S0, K0, _w, _a, _b, _d, _o = run(S0, K0, False)
    c, kd, Ss, rs, _S, _K, worst, cin, cout, dK, origin = run(S0, K0, with_origin)
    if worst > TOLERANCE:
        raise ConservationError(f"hourly conservation residual {worst:.2e} exceeds {TOLERANCE:.0e}")
    if abs(cin - cout - dK) > TOLERANCE * max(cin, 1.0):
        raise ConservationError("window carbon does not balance with the storage stock change")
    return Trace(c, kd, Ss, rs, worst, float(cin), float(cout), float(dK), origin)


def origin_shares(bal: Balance, tr: Trace) -> dict[str, dict[str, float]]:
    """Where each zone's consumed power physically originated over the window (shares sum to 1)."""
    names = bal.zones + [f"{b} (outside model)" for b in bal.boundary]
    out = {}
    for i, z in enumerate(bal.zones):
        row = tr.origin[i] / tr.origin[i].sum()
        out[z] = {names[j]: round(float(row[j]), 4) for j in np.argsort(-row) if row[j] >= 0.005}
    return out

"""M9 marginal emission rates (impact ledger).

Reference algorithm v1.0, "constrained marginal tracing":
1. Learn, per zone, how each supply component responds when the zone needs one more kWh
   (response shares, from the zone's own history; they sum to 1).
2. Each hour, switch off components that physically could not respond (no headroom, slow plant offline,
   border at its limit) and renormalise.
3. Solve all zones together: a zone that leans on imports inherits its neighbours' marginal rates.
4. Storage and reservoir hydro are valued at what the stored energy displaces when released
   (carbon value, computed backward in time).
The pooled statistical estimate (audit) is independent of steps 2-4.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from layers.balance import Balance
from layers.tracing import Trace
from shared.method import RESERVOIR, SLOW_FUELS, VRE


@dataclass
class Shares:
    fuel: np.ndarray        # (Z, K) response share of each fuel group
    unobserved: np.ndarray  # (Z,)
    storage: np.ndarray     # (Z,)
    imports: np.ndarray     # (Z, Z) share met by more net import from modelled zone m
    ext: np.ndarray         # (Z, B)
    identity: np.ndarray    # (Z,) sum of raw shares before clipping; 1.0 when the balance closes (diagnostic)


@dataclass
class Marginal:
    up: np.ndarray           # (Z, T) g/kWh if the zone needs one more kWh (a plant absent, load added)
    down: np.ndarray         # (Z, T) g/kWh if the zone needs one less kWh
    up_immediate: np.ndarray  # (Z, T) same hour only: storage and reservoir response valued at zero
    storage_value: np.ndarray  # (Z, T) carbon value of stored energy, g/kWh
    shares: Shares


def _need(bal: Balance) -> np.ndarray:
    vre = [i for i, k in enumerate(bal.fuels) if k in VRE]
    return bal.consumption - bal.gen[:, vre, :].sum(axis=1)


def learn_shares(bal: Balance) -> Shares:
    """Least squares of each component's hourly change on the change in the zone's own need (no intercept)."""
    Z, K, T = bal.gen.shape
    B = len(bal.boundary)
    dR = np.diff(_need(bal), axis=1)
    den = np.maximum((dR * dR).sum(axis=1), 1e-9)
    vre = np.array([k in VRE for k in bal.fuels])

    def beta(y):  # y: (..., T) with zone on axis 0
        return (np.diff(y, axis=-1) * dR.reshape((Z,) + (1,) * (y.ndim - 2) + (T - 1,))).sum(axis=-1) / den.reshape((Z,) + (1,) * (y.ndim - 2))

    fuel = beta(bal.gen)
    fuel[:, vre] = 0.0
    net_int = bal.imports - np.transpose(bal.imports, (1, 0, 2))          # net import of z from m
    imports = beta(net_int)
    net_ext = bal.ext_imports - bal.ext_exports_by
    ext = beta(net_ext) if B else np.zeros((Z, 0))
    unobs = beta(bal.unobserved)
    sto = beta(bal.discharge - bal.charge)
    raw = (beta(bal.gen), unobs, sto, imports, ext)
    parts = [np.clip(x, 0, None) for x in (fuel, unobs[:, None], sto[:, None], imports, ext)]
    total = np.maximum(sum(p.sum(axis=1) for p in parts), 1e-9)
    fuel, unobs, sto, imports, ext = (p / total[:, None] for p in parts)
    identity = raw[0][:, ~vre].sum(axis=1) + raw[1] + raw[2] + raw[3].sum(axis=1) + raw[4].sum(axis=1)
    return Shares(fuel, unobs.ravel(), sto.ravel(), imports, ext, identity)


def _available(bal: Balance, direction: str) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Boolean masks (fuel (Z,K,T), imports (Z,Z,T), ext (Z,B,T)): can the component move this way this hour?"""
    g = bal.gen
    gmax = np.quantile(g, 0.995, axis=2)[:, :, None]
    gmin = np.quantile(g, 0.005, axis=2)[:, :, None]
    span = np.maximum(gmax - gmin, 1e-9)
    slow = np.array([k in SLOW_FUELS for k in bal.fuels])[None, :, None]
    if direction == "up":
        fuel_ok = (g < gmax - 0.02 * span) & (~slow | (g > 0.05 * gmax))
    else:
        fuel_ok = g > gmin + 0.02 * span
    net = bal.imports - np.transpose(bal.imports, (1, 0, 2))
    hi, lo = np.quantile(net, 0.995, axis=2)[:, :, None], np.quantile(net, 0.005, axis=2)[:, :, None]
    bspan = np.maximum(hi - lo, 1e-9)
    imp_ok = (net < hi - 0.02 * bspan) if direction == "up" else (net > lo + 0.02 * bspan)
    ext_ok = np.ones(bal.ext_imports.shape, dtype=bool)
    return fuel_ok, imp_ok, ext_ok


def marginal(bal: Balance, tr: Trace, fuel_factor: np.ndarray, f_unobserved: np.ndarray,
             boundary_intensity: np.ndarray, sweeps: int = 3) -> Marginal:
    """fuel_factor: (K,) g/kWh. Boundary zones respond at their assumed average intensity (a stated gap)."""
    Z, K, T = bal.gen.shape
    sh = learn_shares(bal)
    res_i = bal.fuels.index(RESERVOIR) if RESERVOIR in bal.fuels else None
    out = {}
    hydro_value = np.zeros(Z)
    for direction in ("up", "down"):
        fuel_ok, imp_ok, ext_ok = _available(bal, direction)
        f = sh.fuel[:, :, None] * fuel_ok                                  # (Z, K, T)
        im = sh.imports[:, :, None] * imp_ok
        ex = sh.ext[:, :, None] * ext_ok
        un = np.broadcast_to(sh.unobserved[:, None], (Z, T))
        st = np.broadcast_to(sh.storage[:, None], (Z, T)) * ((tr.stock_energy > 0) | (bal.charge > 0) if direction == "up" else True)
        tot = f.sum(axis=1) + im.sum(axis=1) + ex.sum(axis=1) + un + st
        dead = tot < 1e-6                                                   # nothing could respond: fall back to learned shares
        f = np.where(dead[:, None, :], sh.fuel[:, :, None], f)
        im = np.where(dead[:, None, :], sh.imports[:, :, None], im)
        ex = np.where(dead[:, None, :], sh.ext[:, :, None], ex)
        st = np.where(dead, sh.storage[:, None], st)
        tot = f.sum(axis=1) + im.sum(axis=1) + ex.sum(axis=1) + un + st
        f, im, ex, un, st = f / tot[:, None, :], im / tot[:, None, :], ex / tot[:, None, :], un / tot, st / tot
        hyd = f[:, res_i, :] if res_i is not None else np.zeros((Z, T))
        ff = fuel_factor.copy()
        own = np.einsum("zkt,k->zt", f, ff) + un * f_unobserved + np.einsum("zbt,b->zt", ex, boundary_intensity)

        def sweep(hv, with_storage=True):
            mer, lam = np.zeros((Z, T)), np.zeros((Z, T))
            nxt = hv.copy()                                                 # terminal value (C6)
            eye = np.eye(Z)
            for t in range(T - 1, -1, -1):
                rhs = own[:, t] + (st[:, t] * nxt + hyd[:, t] * hv if with_storage else 0.0)
                mer[:, t] = np.linalg.solve(eye - im[:, :, t], rhs)
                r = np.clip(tr.release_share[:, t], 0, 1)
                lam[:, t] = r * mer[:, t] + (1 - r) * nxt
                nxt = lam[:, t]
            return mer, lam

        immediate, _ = sweep(np.zeros(Z), with_storage=False)
        if direction == "up":
            hv = (immediate * bal.consumption).sum(axis=1) / bal.consumption.sum(axis=1)
            for _ in range(sweeps):
                mer, lam = sweep(hv)
                hv = (mer * bal.consumption).sum(axis=1) / bal.consumption.sum(axis=1)
            hydro_value = hv
            out["up"], out["lam"], out["imm"] = mer, lam, immediate
        else:
            out["down"], _ = sweep(hydro_value)
    return Marginal(out["up"], out["down"], out["imm"], out["lam"], sh)


def pooled_audit(bal: Balance, E: np.ndarray, horizons=(1, 6, 24)) -> list[dict]:
    """Independent check: system-wide fossil emissions avoided per extra kWh of wind+solar, by time horizon."""
    vre = [i for i, k in enumerate(bal.fuels) if k in VRE]
    V = bal.gen[:, vre, :].sum(axis=(0, 1))
    L = bal.consumption.sum(axis=0)
    y = E.sum(axis=0)
    sto = (bal.discharge - bal.charge).sum(axis=0)
    hyd = bal.gen[:, bal.fuels.index(RESERVOIR), :].sum(axis=0) if RESERVOIR in bal.fuels else np.zeros_like(y)
    T = y.shape[0]
    rows = []
    for h in horizons:
        n = T // h
        if n < 12:
            continue
        agg = lambda x: x[: n * h].reshape(n, h).mean(axis=1)  # noqa: E731
        X = np.column_stack([np.diff(agg(V)), np.diff(agg(L))])
        row = {"horizon_hours": h, "samples": n - 1}
        for name, series in (("avoided_g_per_kwh_vre", y), ("storage_kwh_per_kwh_vre", sto), ("reservoir_kwh_per_kwh_vre", hyd)):
            d = np.diff(agg(series))
            b = np.linalg.lstsq(X, d, rcond=None)[0]
            r = d - X @ b
            se = np.sqrt(np.diag((r @ r / max(len(d) - 2, 1)) * np.linalg.inv(X.T @ X)))
            row[name] = round(float(-b[0]), 3)
            row[name + "_se"] = round(float(se[0]), 3)
            if name == "avoided_g_per_kwh_vre":
                row["induced_g_per_kwh_load"] = round(float(b[1]), 3)
        rows.append(row)
    return rows

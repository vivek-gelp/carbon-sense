"""M1 energy balance: close every zone's hourly balance and expose what is not observed.

generation + unobserved + imports + discharge = consumption + exports + charging
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from shared.method import GridState

MIN_COVERAGE = 0.90      # share of hours with any generation reported
MIN_COMPLETENESS = 0.60  # observed supply / reported load, window mean


@dataclass
class Balance:
    zones: list[str]                 # modelled zones
    boundary: list[str]              # zones outside the model (no or too little data)
    fuels: list[str]
    hours: np.ndarray
    gen: np.ndarray                  # (Z, K, T) >= 0
    unobserved: np.ndarray           # (Z, T) generation needed to close the balance
    consumption: np.ndarray          # (Z, T) incl. network losses
    charge: np.ndarray
    discharge: np.ndarray
    imports: np.ndarray              # (Z, Z, T) imports[z, m] = MW into z from modelled zone m
    ext_imports: np.ndarray          # (Z, B, T) MW into z from boundary zone b
    ext_exports_by: np.ndarray       # (Z, B, T) MW out of z to boundary zone b
    stats: dict[str, dict]           # per original zone: status and data-quality numbers

    @property
    def total_gen(self) -> np.ndarray:
        return self.gen.sum(axis=1)

    @property
    def ext_exports(self) -> np.ndarray:
        return self.ext_exports_by.sum(axis=1)

    @property
    def inflow(self) -> np.ndarray:
        return self.total_gen + self.unobserved + self.discharge + self.imports.sum(axis=1) + self.ext_imports.sum(axis=1)


def build(state: GridState) -> Balance:
    T = state.n_hours
    reported = ~np.isnan(state.gen).all(axis=1)                      # (Zall, T)
    gen_all = np.clip(np.nan_to_num(state.gen), 0, None)
    stats, modelled = {}, []
    for zi, z in enumerate(state.zones):
        coverage = float(reported[zi].mean())
        has_load = not np.isnan(state.load[zi]).all()
        net_imp = sum(np.nan_to_num(f) for (imp, _), f in state.flows.items() if imp == z)
        supply = gen_all[zi].sum(axis=0) + state.discharge[zi] - state.charge[zi] + net_imp
        completeness = float(np.nanmean(supply) / np.nanmean(state.load[zi])) if has_load else float("nan")
        ok = coverage >= MIN_COVERAGE and has_load and completeness >= MIN_COMPLETENESS
        reason = None if ok else ("the source has no data for this window" if not has_load and coverage == 0 else
                                  "no load reported" if not has_load else
                                  f"generation reported in {coverage:.0%} of hours" if coverage < MIN_COVERAGE else
                                  f"reported supply covers {completeness:.0%} of load")
        stats[z] = {"status": "modelled" if ok else "boundary", "reason": reason,
                    "hours_with_generation_data": round(coverage, 4)}
        if ok:
            modelled.append(z)
    ix = {z: i for i, z in enumerate(modelled)}
    boundary = sorted({exp for (imp, exp) in state.flows if imp in ix and exp not in ix})
    bx = {b: i for i, b in enumerate(boundary)}
    Z, B = len(modelled), len(boundary)
    src = [state.zones.index(z) for z in modelled]
    gen = gen_all[src]
    charge, discharge, load = state.charge[src], state.discharge[src], state.load[src]
    imports, ext_imports, ext_exports_by = np.zeros((Z, Z, T)), np.zeros((Z, B, T)), np.zeros((Z, B, T))
    for (imp, exp), f in state.flows.items():
        if imp not in ix:
            continue
        f = np.nan_to_num(f)
        if exp in ix:
            imports[ix[imp], ix[exp]] += np.clip(f, 0, None)
        else:
            ext_imports[ix[imp], bx[exp]] += np.clip(f, 0, None)
            ext_exports_by[ix[imp], bx[exp]] += np.clip(-f, 0, None)
    implied = gen.sum(axis=1) + discharge + imports.sum(axis=1) + ext_imports.sum(axis=1) - charge - imports.sum(axis=0) - ext_exports_by.sum(axis=1)
    unobserved = np.where(np.isnan(load), 0.0, np.clip(load - implied, 0, None))
    unobserved = np.maximum(unobserved, np.clip(-implied, 0, None))   # consumption can never be negative
    consumption = implied + unobserved
    for z, i in ix.items():
        tot = consumption[i].sum()
        stats[z].update({
            "unobserved_share": round(float(unobserved[i].sum() / tot), 4),
            "import_share": round(float((imports[i].sum() + ext_imports[i].sum()) / tot), 4),
            "boundary_import_share": round(float(ext_imports[i].sum() / tot), 4),
            "mean_consumption_mw": round(float(consumption[i].mean()), 1),
        })
    return Balance(modelled, boundary, state.fuels, state.hours, gen, unobserved, consumption, charge, discharge,
                   imports, ext_imports, ext_exports_by, stats)

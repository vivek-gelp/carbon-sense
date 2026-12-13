"""Carbon Sense method constants and the shared grid data model (carbon-method/1.1.0).

Everything a result depends on that is a choice, not a measurement, lives here or in
data/registry, so the gap register can publish it. Change a value -> bump METHOD_VERSION.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field

import numpy as np

METHOD_VERSION = "carbon-method/1.1.0"

# Fuel carbon content (kg CO2 per GJ of fuel, IPCC 2006 Guidelines vol. 2 table 2.2 defaults)
# and an ASSUMED fleet net electrical efficiency. Direct factor = 3.6 * EF / efficiency (g/kWh).
# These are tier-D defaults; plant-specific measured factors replace them where they exist.
FUEL_DEFAULTS: dict[str, tuple[float, float, str]] = {
    "Fossil brown coal / lignite": (101.0, 0.35, "IPCC lignite; efficiency assumed"),
    "Fossil hard coal": (94.6, 0.39, "IPCC other bituminous coal; efficiency assumed"),
    "Fossil gas": (56.1, 0.50, "IPCC natural gas; efficiency assumed (mix of CCGT, OCGT, CHP)"),
    "Fossil oil": (77.4, 0.37, "IPCC residual fuel oil; efficiency assumed"),
    "Fossil oil shale": (107.0, 0.33, "IPCC oil shale; efficiency assumed"),
    "Fossil peat": (106.0, 0.36, "IPCC peat; efficiency assumed"),
}
# Fuels with no clean fuel-chemistry default: flat ASSUMED factors, low confidence.
FLAT_DEFAULTS: dict[str, tuple[float, str]] = {
    "Fossil coal-derived gas": (1500.0, "assumed; blast-furnace and coke-oven gas mixes vary widely"),
    "Waste": (600.0, "assumed; fossil share of waste and low electrical efficiency"),
    "Others": (500.0, "assumed; unspecified generation"),
}
# Lifecycle factors, g CO2e/kWh (IPCC AR5 WG3 Annex III medians).
LIFECYCLE: dict[str, float] = {
    "Fossil brown coal / lignite": 1040 + 70, "Fossil hard coal": 873 + 70, "Fossil gas": 404 + 86,
    "Fossil oil": 753 + 87, "Fossil oil shale": 1167 + 70, "Fossil peat": 1060 + 70,
    "Fossil coal-derived gas": 1500.0, "Waste": 600.0, "Others": 500.0,
    "Nuclear": 12, "Biomass": 230, "Solar": 45, "Wind onshore": 11, "Wind offshore": 12,
    "Hydro Run-of-River": 24, "Hydro water reservoir": 24, "Geothermal": 38, "Other renewables": 30,
}
FACTOR_BAND = 0.10          # +/- applied to default direct factors for the low/high runs
BOUNDARY_BAND = 0.50        # +/- applied to assumed boundary-zone intensities
STORAGE_EFFICIENCY = 0.75   # ASSUMED round-trip efficiency of pumped storage and batteries
SLOW_FUELS = ("Fossil brown coal / lignite", "Fossil hard coal", "Fossil oil shale", "Fossil peat", "Nuclear")
VRE = ("Solar", "Wind onshore", "Wind offshore")
RESERVOIR = "Hydro water reservoir"

CONVENTIONS = {
    "C1": "Power mixes proportionally at each zone (proportional sharing).",
    "C2": "One-hour steps.",
    "C3": "Headline is direct (combustion) CO2; lifecycle is shown beside it.",
    "C4": "Storage keeps one blended carbon account (weighted average), not first-in-first-out.",
    "C5": "Unobserved generation takes the zone's observed generation intensity that hour; band from zero to the zone's fossil-mix factor.",
    "C6": "Stored energy and reservoir water not released within the window are valued at the zone's mean marginal rate over the window.",
    "C7": "One reference algorithm (constrained marginal tracing) sets impact; the pooled statistical estimate only audits it.",
    "C8": "Actions above 1% of zone demand need a with/without run, not rate times quantity.",
    "C9": "Records are preliminary, then final; a final record never changes, corrections go to a restatement register.",
    "C10": "Impact is never netted against footprint.",
}

TIERS = {
    "A": "metered per unit, hourly or finer",
    "B": "measured per zone and fuel, hourly",
    "C": "modelled",
    "D": "annual statistics or assumed default",
}


def direct_factor(fuel: str) -> float:
    """Default direct emission factor in g CO2 per kWh net electricity; 0 for non-fossil fuels."""
    if fuel in FUEL_DEFAULTS:
        ef, eta, _ = FUEL_DEFAULTS[fuel]
        return 3.6 * ef / eta
    if fuel in FLAT_DEFAULTS:
        return FLAT_DEFAULTS[fuel][0]
    return 0.0


def lifecycle_factor(fuel: str) -> float:
    return float(LIFECYCLE.get(fuel, direct_factor(fuel)))


@dataclass
class GridState:
    """Hourly observed grid for a set of zones. Power in MW (= MWh per one-hour step)."""

    zones: list[str]
    hours: np.ndarray                      # unix seconds, start of each hour, shape (T,)
    fuels: list[str]
    gen: np.ndarray                        # (Z, K, T) net generation by fuel; NaN = not reported
    load: np.ndarray                       # (Z, T) demand incl. network losses; NaN = not reported
    charge: np.ndarray                     # (Z, T) storage charging, >= 0
    discharge: np.ndarray                  # (Z, T) storage discharge, >= 0
    flows: dict[tuple[str, str], np.ndarray]  # (importer, exporter-name) -> (T,) net import MW, + = import
    sources: list[dict] = field(default_factory=list)  # provenance: url, fetched_at, sha256 per raw file

    @property
    def n_hours(self) -> int:
        return int(self.hours.shape[0])


def content_hash(obj) -> str:
    """Stable SHA-256 of a JSON-serialisable object (sorted keys, no whitespace)."""
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(",", ":"), default=_np).encode()).hexdigest()


def _np(o):
    if isinstance(o, np.ndarray):
        return o.tolist()
    if isinstance(o, np.generic):
        return o.item()
    raise TypeError(type(o))


def merge_states(base: GridState, other: GridState) -> GridState:
    """Combine two sources over the same hours. A zone present in both takes `other`'s data entirely
    (generation, load, storage and its own flow reports): one zone, one source."""
    if not np.array_equal(base.hours, other.hours):
        raise ValueError("sources cover different hours")
    zones = base.zones + [z for z in other.zones if z not in base.zones]
    fuels = base.fuels + [k for k in other.fuels if k not in base.fuels]
    Z, K, T = len(zones), len(fuels), base.n_hours
    gen, load = np.full((Z, K, T), np.nan), np.full((Z, T), np.nan)
    charge, discharge = np.zeros((Z, T)), np.zeros((Z, T))
    for src in (base, other):
        for zi, z in enumerate(src.zones):
            i = zones.index(z)
            gen[i] = np.nan
            for ki, k in enumerate(src.fuels):
                gen[i, fuels.index(k)] = src.gen[zi, ki]
            load[i], charge[i], discharge[i] = src.load[zi], src.charge[zi], src.discharge[zi]
    flows = {k: v for k, v in base.flows.items() if k[0] not in other.zones}
    flows.update(other.flows)
    return GridState(zones=zones, hours=base.hours, fuels=fuels, gen=gen, load=load, charge=charge, discharge=discharge,
                     flows=flows, sources=base.sources + other.sources)

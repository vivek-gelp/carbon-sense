"""C8: the with/without run for a plant, load or battery too large for a marginal rate (above 1% of zone demand).
Rebuilds the grid model for the window from raw files, then asks what the rest of the grid would have had to do
without the action.

python -m services.jobs.large_action --raw data/raw/2026-11 --start 2026-11-01T00:00Z --hours 720 --with-elexon \\
    --zone Germany --generation plant.csv            # or --load extra_load.csv
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from data.registry import boundary_vector
from data.sources import elexon
from data.sources.energy_charts import COUNTRIES, parse
from features import impact
from layers.balance import build
from layers.emissions import emissions, factors, unobserved_factor
from layers.marginal import large_action, marginal
from layers.tracing import trace
from services.jobs.statement import MeterFileError, read_hourly_csv
from shared.method import METHOD_VERSION, merge_states


def run(raw: str, start: str, hours: int, zone: str, generation_kwh: np.ndarray | None = None, load_kwh: np.ndarray | None = None,
        countries: list[str] | None = None, with_elexon: bool = False) -> dict:
    """generation: a plant that ran (what would the grid have done without it). load: a load that ran."""
    if (generation_kwh is None) == (load_kwh is None):
        raise ValueError("give generation or load, not both")
    state = parse(raw, countries or list(COUNTRIES), start, hours)
    if with_elexon:
        state = merge_states(state, elexon.parse(raw, start, hours))
    bal = build(state)
    if zone not in bal.zones:
        raise MeterFileError(f"zone '{zone}' is not modelled in this window")
    E = emissions(bal)
    fu = unobserved_factor(bal, E, "neutral")
    bvec = np.array(boundary_vector(bal.boundary))
    tr = trace(bal, E, fu, bvec)
    marg = marginal(bal, tr, factors(bal.fuels), fu, bvec)
    series = np.nan_to_num(generation_kwh if generation_kwh is not None else load_kwh) / 1000.0     # kWh per hour -> MW
    # Without the plant the grid needs its output from elsewhere (+). Without the load the grid needs less (-).
    delta = series if generation_kwh is not None else -series
    r = large_action(bal, tr, marg, factors(bal.fuels), fu, bvec, zone, delta)
    z = bal.zones.index(zone)
    return {
        "kind": "impact statement by with/without run (not a tradable credit; never netted against a footprint)",
        "zone": zone, "window_start": start, "hours": hours, "method_version": METHOD_VERSION, "state": "preliminary",
        "action": "generation" if generation_kwh is not None else "load",
        "energy_mwh": float(series.sum()), "peak_mw": float(series.max()),
        "peak_share_of_zone_demand": float((series / bal.consumption[z]).max()),
        "needed_with_without_run": impact.needs_with_without_run(series, bal.consumption[z]),
        ("saving_kg" if generation_kwh is not None else "caused_kg"): abs(r["kg"]),
        "g_per_kwh": r["g_per_kwh"],
        "rate_times_quantity_kg": abs(r["rate_times_quantity_kg"]),
        "difference_from_rate_method": (abs(r["kg"]) - abs(r["rate_times_quantity_kg"])) / abs(r["rate_times_quantity_kg"]) if r["rate_times_quantity_kg"] else 0.0,
        "share_redirected_by_limits": r["share_redirected_by_limits"],
        "share_beyond_known_headroom": r["share_beyond_known_headroom"],
        "share_on_uncapped_components": r["share_on_uncapped_components"],
        "note": "Headroom comes from each plant group's, border's and storage's observed range in this window, not from plant data. "
                "The share beyond known headroom was placed by learned shares without a limit and is the least certain part. "
                "Unreported generation and flows from outside the model have no observed range and are not capped; "
                "share_on_uncapped_components says how much of the action was placed on them.",
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--raw", required=True)
    ap.add_argument("--start", required=True)
    ap.add_argument("--hours", type=int, required=True)
    ap.add_argument("--zone", required=True)
    ap.add_argument("--generation", default=None)
    ap.add_argument("--load", default=None)
    ap.add_argument("--countries", default=None)
    ap.add_argument("--with-elexon", action="store_true")
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    import datetime as dt
    first = int(dt.datetime.fromisoformat(a.start.replace("Z", "+00:00")).timestamp())
    try:
        gen = read_hourly_csv(a.generation, first, a.hours) if a.generation else None
        load = read_hourly_csv(a.load, first, a.hours) if a.load else None
        result = run(a.raw, a.start, a.hours, a.zone, gen, load, a.countries.split(",") if a.countries else None, a.with_elexon)
    except (MeterFileError, ValueError) as e:
        raise SystemExit(f"stopped: {e}") from None
    text = json.dumps(result, indent=1)
    if a.out:
        Path(a.out).write_text(text)
    print(text)
    return result

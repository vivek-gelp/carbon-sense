"""The public gap register: what Carbon Sense does not know, per zone and overall, and what stands in for it.
A number is only published together with its gaps; a gap is never filled silently."""
from __future__ import annotations

from data.registry import DEFAULT_BOUNDARY, boundary_intensities
from layers.balance import MIN_COMPLETENESS, MIN_COVERAGE, Balance
from layers.marginal import Marginal
from layers.tracing import Trace
from shared.method import BOUNDARY_BAND, CONVENTIONS, FACTOR_BAND, FLAT_DEFAULTS, FUEL_DEFAULTS, METHOD_VERSION, STORAGE_EFFICIENCY, direct_factor

ENABLED = True
GRADES = ((0.10, "A"), (0.20, "B"), (0.35, "C"), (0.60, "D"))

KNOWN_GAPS = [
    {"gap": "The marginal rate sits 7 to 10% below the observed 24-hour response in each of three months tested",
     "effect": "impact statements are likely on the low side by that much",
     "closes_with": "a method change to the learned shares for delayed response behind storage and reservoir hydro; see services/research/three_month_check"},
    {"gap": "In with/without runs, unreported generation and flows from outside the model are not capped (nothing is observed to cap them by)",
     "effect": "a very large action can place more on them than they could deliver; each result reports the share placed on uncapped components",
     "closes_with": "reported generation for the unobserved part and modelling the neighbouring zones"},
    {"gap": "With/without runs take headroom from each plant group's, border's and storage's observed range in the window, not from capacities and outages",
     "effect": "a group that did not move in the window looks immovable; the share placed beyond known headroom is reported",
     "closes_with": "unit capacities and availability (ENTSO-E outages, operator data)"},
    {"gap": "Emission factors are fuel defaults, not plant-specific", "effect": "every zone; band of +/-10% applied",
     "closes_with": "unit-level measured emissions (EU ETS, US CEMS, India CEA station data) or operator-supplied data"},
    {"gap": "Part-load efficiency and start-up fuel are not modelled", "effect": "understates emissions of plants cycling for wind and solar",
     "closes_with": "unit-level output and heat-rate curves"},
    {"gap": "Curtailed wind and solar are not reported in the source", "effect": "marginal rates are too high in hours with curtailment",
     "closes_with": "operator curtailment reports; for India, RLDC curtailment instructions"},
    {"gap": "No network inside a zone", "effect": "one intensity per country; congestion inside a country is invisible",
     "closes_with": "substation-level network and line flows"},
    {"gap": "Boundary zones use assumed average intensities, also as their marginal rate", "effect": "zones importing from outside the model",
     "closes_with": "adding those zones' data"},
    {"gap": "Storage efficiency is one assumed value", "effect": "storage discharge intensity", "closes_with": "per-plant efficiency"},
    {"gap": "Reservoir hydro is valued at the window-mean marginal rate (C6), not its real release schedule", "effect": "marginal rates in hydro-heavy zones",
     "closes_with": "reservoir levels and inflows"},
    {"gap": "Marginal response shares are learned from one window of history", "effect": "noisy for small zones",
     "closes_with": "longer history; operator-published marginal units"},
    {"gap": "Great Britain is seen at transmission level only: rooftop solar and small wind appear as lower demand",
     "effect": "United Kingdom intensity is per kWh of transmission demand, slightly above the true figure on sunny hours",
     "closes_with": "the system operator's embedded solar and wind estimates"},
    {"gap": "Northern Ireland is not modelled", "effect": "flows between Great Britain, Ireland and Northern Ireland use an assumed intensity",
     "closes_with": "SEMO / EirGrid all-island data"},
    {"gap": "Results are preliminary: source data can be revised", "effect": "all values", "closes_with": "settlement-grade data, then a final record"},
    {"gap": "Source data licence terms not yet confirmed for republication", "effect": "publication", "closes_with": "written terms from each source"},
]


def _grade(rel_band: float) -> str:
    for limit, g in GRADES:
        if rel_band < limit:
            return g
    return "E"


def register(bal: Balance, low: Trace, central: Trace, high: Trace, marg: Marginal) -> dict:
    w = bal.consumption
    mean = lambda tr, i: float((tr.intensity[i] * w[i]).sum() / w[i].sum())  # noqa: E731
    zones = []
    for z, st in bal.stats.items():
        row = {"zone": z, **st}
        if st["status"] == "modelled":
            i = bal.zones.index(z)
            c, lo, hi = mean(central, i), mean(low, i), mean(high, i)
            rel = (hi - lo) / max(c, 1.0) if c >= 20 else (hi - lo) / 20.0   # near-zero grids: judge the band in absolute terms
            row.update({
                "tier": "B", "intensity_g_per_kwh": round(c), "low": round(lo), "high": round(hi),
                "band_relative": round(rel, 3), "confidence_grade": _grade(rel),
                "marginal_response_unobserved_share": round(float(marg.shares.unobserved[i]), 3),
                "marginal_response_storage_share": round(float(marg.shares.storage[i]), 3),
            })
        else:
            row.update({"tier": "D", "confidence_grade": "not modelled"})
        zones.append(row)
    reg = boundary_intensities()
    assumptions = (
        [{"name": f"direct factor: {k}", "value": round(direct_factor(k)), "unit": "g/kWh",
          "basis": f"3.6 x {ef} kg/GJ / efficiency {eta}; {note}"} for k, (ef, eta, note) in FUEL_DEFAULTS.items()]
        + [{"name": f"direct factor: {k}", "value": v, "unit": "g/kWh", "basis": note} for k, (v, note) in FLAT_DEFAULTS.items()]
        + [{"name": "storage round-trip efficiency", "value": STORAGE_EFFICIENCY, "unit": "share", "basis": "assumed"},
           {"name": "band on default factors", "value": FACTOR_BAND, "unit": "+/- share", "basis": "assumed"},
           {"name": "band on boundary intensities", "value": BOUNDARY_BAND, "unit": "+/- share", "basis": "assumed"},
           {"name": "zone is modelled when generation is reported in at least", "value": MIN_COVERAGE, "unit": "share of hours", "basis": "rule"},
           {"name": "and reported supply covers at least", "value": MIN_COMPLETENESS, "unit": "share of load", "basis": "rule"}]
        + [{"name": f"boundary intensity: {b}", "value": reg.get(b, {}).get("g_per_kwh", DEFAULT_BOUNDARY), "unit": "g/kWh",
            "basis": reg.get(b, {}).get("basis", "ASSUMED default")} for b in bal.boundary]
    )
    modelled = [r for r in zones if r["status"] == "modelled"]
    return {
        "method_version": METHOD_VERSION,
        "summary": {
            "zones_modelled": len(modelled), "zones_not_modelled": len(zones) - len(modelled),
            "boundary_zones": bal.boundary,
            "grades": {g: sum(1 for r in modelled if r["confidence_grade"] == g) for g in "ABCDE"},
            "unobserved_generation_share": round(float(bal.unobserved.sum() / w.sum()), 4),
            "conservation_residual": central.max_residual,
        },
        "zones": sorted(zones, key=lambda r: (r["status"] != "modelled", -r.get("band_relative", 0))),
        "assumptions": assumptions,
        "conventions": CONVENTIONS,
        "known_gaps": KNOWN_GAPS,
        "how_to_close_a_gap": "Send a public source or measured data for a zone or plant. Better data replaces a default, narrows the band, and is credited in the register.",
    }


def band_runs():
    """The three runs that bound every footprint result: (factor scale, unobserved mode, boundary scale)."""
    return {"low": (1 - FACTOR_BAND, "zero", 1 - BOUNDARY_BAND), "central": (1.0, "neutral", 1.0),
            "high": (1 + FACTOR_BAND, "fossil", 1 + BOUNDARY_BAND)}

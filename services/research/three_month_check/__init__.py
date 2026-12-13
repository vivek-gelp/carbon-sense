"""Study: is the method stable from month to month? Reads built windows and puts their headline numbers side by side.

A study, not part of the product: nothing imports it. It reads only the JSON a build wrote.
"""
from __future__ import annotations

import json
from pathlib import Path

ZONES = ("Germany", "France", "Poland", "Spain", "Italy", "United Kingdom")


def read(folder: str | Path) -> dict:
    """Headline numbers of one built window."""
    d = json.loads((Path(folder) / "carbon.json").read_text())
    s, z = d["system"], {r["zone"]: r for r in d["zones"]}
    audit = {a["horizon_hours"]: a for a in d["audit"]}
    grades: dict[str, int] = {}
    for r in d["zones"]:
        grades[r["confidence_grade"]] = grades.get(r["confidence_grade"], 0) + 1
    return {
        "window": d["meta"]["window_start"][:7], "method": d["meta"]["method_version"], "zones": s["zones"],
        "average": s["average_g_per_kwh"], "marginal_up": s["marginal_up_g_per_kwh"], "same_hour": s["marginal_same_hour_g_per_kwh"],
        "residual": s["conservation_residual"],
        "audit_24h": audit.get(24, {}).get("avoided_g_per_kwh_vre"), "audit_24h_se": audit.get(24, {}).get("avoided_g_per_kwh_vre_se"),
        "grades": dict(sorted(grades.items())),
        "consumed": {k: z[k]["consumption_g_per_kwh"] for k in ZONES if k in z},
        "band": {k: (z[k]["low"], z[k]["high"]) for k in ZONES if k in z},
        "marginal": {k: z[k]["marginal_up_g_per_kwh"] for k in ZONES if k in z},
    }


def table(folders: list[str | Path]) -> str:
    """Markdown table, one column per window."""
    rows = [read(f) for f in folders]
    n = lambda v, f="{:.0f}": "n/a" if v is None else f.format(v)
    out = ["| | " + " | ".join(r["window"] for r in rows) + " |", "|---|" + "---|" * len(rows)]
    line = lambda name, cells: out.append(f"| {name} | " + " | ".join(cells) + " |")
    line("Zones modelled", [str(r["zones"]) for r in rows])
    line("Conservation residual", [f"{r['residual']:.1e}" for r in rows])
    line("Average, g/kWh", [n(r["average"]) for r in rows])
    line("Marginal (reference algorithm), g/kWh", [n(r["marginal_up"]) for r in rows])
    line("Marginal, same hour only, g/kWh", [n(r["same_hour"]) for r in rows])
    line("Audit: observed 24 h response, g/kWh", [f"{n(r['audit_24h'])} ± {n(r['audit_24h_se'])}" for r in rows])
    line("Grades", [", ".join(f"{k} {v}" for k, v in r["grades"].items()) for r in rows])
    for z in ZONES:
        line(f"{z} consumed (range)", [f"{n(r['consumed'].get(z))} ({n(r['band'][z][0])} to {n(r['band'][z][1])})" if z in r["consumed"] else "n/a" for r in rows])
    for z in ZONES:
        line(f"{z} marginal", [n(r["marginal"].get(z)) for r in rows])
    return "\n".join(out)

"""Registry of assumed values that stand in for missing data. Everything here is published in the gap register."""
from __future__ import annotations

import csv
from pathlib import Path

DEFAULT_BOUNDARY = 400.0  # g/kWh for a boundary zone with no registry row (ASSUMED)


def boundary_intensities() -> dict[str, dict]:
    with open(Path(__file__).parent / "boundary_intensity.csv", newline="") as f:
        return {r["zone"]: {"g_per_kwh": float(r["intensity_g_per_kwh"]), "basis": r["basis"], "checked": r["checked"]}
                for r in csv.DictReader(f)}


def boundary_vector(names: list[str]) -> list[float]:
    reg = boundary_intensities()
    return [reg[n]["g_per_kwh"] if n in reg else DEFAULT_BOUNDARY for n in names]

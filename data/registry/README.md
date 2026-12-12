# data/registry

## Purpose
Assumed carbon intensities for neighbours outside the model (boundary zones). Every value is marked ASSUMED with its basis and is published in the gap register.

## Inputs
`boundary_intensity.csv` (zone, g_per_kwh, basis).

## Outputs
`boundary_intensities()`, `boundary_vector(names)`, `DEFAULT_BOUNDARY` for a neighbour not in the file.

## How to run and test
`python -m pytest -q data/registry`

## Depends on
Nothing.

## How it fails
An unknown neighbour silently takes the default (400 g/kWh) and shows as 'ASSUMED default' in the register. Each value carries a band of plus or minus 50% in the low and high runs.

## Data freshness
Hand-set on 11 Dec 2026. Replace a row with a measured hourly series as soon as that zone joins the model.

## Owner and status
Vivek (owner). Built 11 Dec 2026 as part of method v1.0; tested on 26 European zones for November 2026.

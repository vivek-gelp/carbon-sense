# features/impact

## Purpose
M10: what an action changed, using marginal rates: a plant's saving, a battery's saving (can be negative), a shifted load. Never netted against a footprint (C10). Switch: `ENABLED`.

## Inputs
Hourly generation, charge, discharge or shifted kWh; marginal rates from `layers/marginal`.

## Outputs
Saving in kg CO2 and g/kWh.

## How to run and test
`python -m pytest -q features/impact`

## Depends on
numpy only; takes arrays.

## How it fails
`LargeActionError` when an action is above 1% of zone demand in any hour: rate times quantity is not valid there and a with/without run is needed (C8, not yet built). Outputs are impact statements, not tradable credits.

## Data freshness
As fresh as the rates passed in.

## Owner and status
Vivek (owner). Built 11 Dec 2026 as part of method v1.0; tested on 26 European zones for November 2026.

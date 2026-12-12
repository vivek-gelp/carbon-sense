# layers/balance

## Purpose
M1: build the hourly energy balance of every zone and decide which zones can be modelled. Any shortfall between reported supply and load becomes 'unobserved generation' (never hidden).

## Inputs
A `GridState` from a source.

## Outputs
`Balance`: generation by fuel, unobserved generation, consumption, storage charge and discharge, imports between modelled zones, imports from and exports to boundary zones, and per-zone stats (status, reason, unobserved share, import share).

## How to run and test
`python -m pytest -q layers/balance`

## Depends on
`shared/method`.

## How it fails
A zone is moved to the boundary (not modelled) when generation is reported in under 90% of hours, load is missing, or reported supply covers under 60% of load. The reason is recorded in stats and shown publicly.

## Data freshness
Follows the source.

## Owner and status
Vivek (owner). Built 11 Dec 2026 as part of method v1.0; tested on 26 European zones for November 2026.

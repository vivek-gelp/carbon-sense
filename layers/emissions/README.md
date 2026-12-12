# layers/emissions

## Purpose
M2: chimney emissions per zone and hour from generation by fuel and emission factors; the factor given to unobserved generation (C5).

## Inputs
`Balance`; factors from `shared/method`.

## Outputs
`emissions()` in kg per hour, `factors()` in g/kWh, `unobserved_factor()` with modes zero, neutral, fossil (the low, central and high runs).

## How to run and test
`python -m pytest -q layers/emissions`

## Depends on
`layers/balance`, `shared/method`.

## How it fails
Default factors are per fuel, not per plant, and ignore part-load and start-up fuel: both are listed gaps and carry a plus or minus 10% band.

## Data freshness
Constants until plant-level data (EU ETS, US CEMS, CEA) is added.

## Owner and status
Vivek (owner). Built 11 Dec 2026 as part of method v1.0; tested on 26 European zones for November 2026.

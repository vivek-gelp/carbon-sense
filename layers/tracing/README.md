# layers/tracing

## Purpose
M3, M4, M7, M8: follow carbon through the wires and through storage, hour by hour, so every gram emitted is assigned to exactly one consumed kWh. Also gives where each zone's power physically came from.

## Inputs
`Balance`, emissions, unobserved factor, boundary intensities, storage efficiency.

## Outputs
`Trace`: consumption intensity per zone and hour, storage discharge intensity, storage carbon stock, the conservation residual, carbon in / assigned / stock change, and the origin matrix. `origin_shares()` gives origin by zone.

## How to run and test
`python -m pytest -q layers/tracing` (hand-worked two-zone, transit and storage cases; conservation on real data).

## Depends on
`layers/balance`, `layers/emissions` (types only), `shared/method`.

## How it fails
Raises `ConservationError` and stops the run if carbon in and carbon out differ by more than 1e-9 in any hour. One node per zone: congestion inside a country is invisible (known gap).

## Data freshness
Follows the source.

## Owner and status
Vivek (owner). Built 11 Dec 2026 as part of method v1.0; tested on 26 European zones for November 2026.

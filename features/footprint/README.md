# features/footprint

## Purpose
M5 and M6: a consumer's footprint from hourly meter data under three rulebooks side by side (annual average, hourly location, hourly matched with residual mix). Switch: `ENABLED`.

## Inputs
Hourly consumption (kWh), zone intensity from tracing, loss share, contracted plant generation, optional origin limit.

## Outputs
kg CO2 and g/kWh per rulebook, matched share.

## How to run and test
`python -m pytest -q features/footprint`

## Depends on
numpy only; takes arrays, so it does not import layers.

## How it fails
Refuses a loss share outside 0 to 1 and claims larger than the zone's energy. Results inherit the band of the zone intensity.

## Data freshness
As fresh as the meter data and the zone results passed in.

## Owner and status
Vivek (owner). Built 11 Dec 2026 as part of method v1.0; tested on 26 European zones for November 2026. No customer data is in the repo.

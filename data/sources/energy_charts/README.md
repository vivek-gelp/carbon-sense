# data/sources/energy_charts

## Purpose
Fetch and parse hourly generation by fuel, load, storage and cross-border physical flows per country from Energy-Charts (Fraunhofer ISE).

## Inputs
`https://api.energy-charts.info/public_power` and `/cbpf` with `country`, `start`, `end`. No key. Raw responses are saved untouched in `data/raw/<window>/` with a `.meta.json` (URL, fetch time, SHA-256); raw folders are not committed. `samples/` holds real 48-hour cuts for four countries for tests.

## Outputs
`parse()` returns a `GridState` (MW, hourly means of the quarter-hour data; flows keyed by importer and exporter, positive = import).

## How to run and test
`python -m pytest -q data/sources/energy_charts`. Fetch: `python -m services.jobs.build_month --fetch ...`.

## Depends on
`shared/method`.

## How it fails
`IngestError` stops the run on a missing field, fewer than two time steps, large negative generation, or a country with no generation series. When the source answers 404 for a country and window, that is recorded in the `.meta.json` and the country is kept as an empty zone (published as not modelled); a 429 rate limit is retried after 20, 60 and 120 seconds. A country that reports too little is not an error here: `layers/balance` moves it to the boundary and the gap register says why.

## Data freshness
The source updates within hours; values can be revised for weeks, so results are marked preliminary. Licence terms for republication are not yet confirmed (listed as a known gap).

## Owner and status
Vivek (owner). Built 11 Dec 2026 as part of method v1.0; tested on 26 European zones for November 2026.

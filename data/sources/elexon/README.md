# data/sources/elexon

## Purpose
Great Britain's half-hourly generation by fuel, pumped storage, interconnector flows and demand from Elexon Insights (BMRS). It closes a gap the first source left: Energy-Charts carries no usable load or generation for the United Kingdom.

## Inputs
`https://data.elexon.co.uk/bmrs/api/v1/datasets/FUELHH` and `/demand/outturn`, by settlement date, at most 7 days per call, no key. Raw responses are saved untouched as `elexon_<kind>_<first day>.json` with a `.meta.json` (URL, fetch time, SHA-256) in the window's raw folder (not committed). `samples/` holds two real days for tests.

## Outputs
`parse()` returns a one-zone `GridState` named "United Kingdom" (the name neighbouring zones' flow data uses): hourly means in MW, CCGT and OCGT as gas, pumped storage split into charge and discharge, interconnectors as signed flows to France, Netherlands, Belgium, Norway, Denmark, Ireland and Northern Ireland.

## How to run and test
`python -m pytest -q data/sources/elexon`. Fetch and build: `python -m services.jobs.build_month --fetch --with-elexon ...`.

## Depends on
`shared/method`.

## How it fails
`IngestError` stops the run when files are missing or empty, a field is missing, generation is strongly negative, or a fuel type appears that is not in `FUEL_MAP` (so nothing new is silently counted or dropped). Known limits, all in the gap register: transmission-level only (rooftop solar and small wind show up as lower demand), all wind is one series, Northern Ireland is outside. Rows repeated across overlapping chunk files are counted once.

## Data freshness
Half-hourly, published within the hour; initial outturn values can be revised, so results stay preliminary. Reuse terms to be confirmed before public launch.

## Owner and status
Vivek (owner). Built 12 Dec 2026. Used when the job runs with `--with-elexon`.

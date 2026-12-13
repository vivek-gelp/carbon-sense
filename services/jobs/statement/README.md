# services/jobs/statement

## Purpose
Turn one customer's meter file into a buyer footprint report (three rulebooks side by side, with the range and the hourly-matching share of a contract) or an impact statement for a plant or battery.

## Inputs
A built window folder (`carbon.json`, `grid.json` from `build_month`), a zone, and CSV files of `timestamp,kwh` (UTC, start of interval, hourly or finer). `samples/` holds synthetic files only. Real customer files stay outside the repo.

## Outputs
JSON on screen and optionally to `--out`: the numbers, plus zone, window, state, method version, source, the grid result's fingerprint and the zone's confidence grade.

## How to run and test
`python -m services.jobs.statement buyer --window out/2026-11 --zone Germany --meter services/jobs/statement/samples/synthetic_factory_meter_15min.csv --contract services/jobs/statement/samples/synthetic_solar_plant.csv`; `python -m services.jobs.statement impact --window out/2026-11 --zone Germany --generation <file>`; tests: `python -m pytest -q services/jobs/statement`.

## Depends on
`features/footprint`, `features/impact`, `shared/method`, and a window built by `services/jobs/build_month`.

## How it fails
Stops with the line number on an unreadable row, when no reading falls inside the window, when the zone is not modelled, on negative values, and when a plant or battery is above 1% of the zone's demand in any hour (use the with/without run, `services/jobs/large_action`). Hours without a reading are left out and counted in the output, never treated as zero consumption. The residual mix is not applied yet: unmatched hours use the grid intensity.

## Data freshness
As fresh as the window used; the output repeats its state (preliminary) and build fingerprint.

## Owner and status
Vivek (owner). Built 12 Dec 2026; tested on synthetic files only, no real customer data yet.

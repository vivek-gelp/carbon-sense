# services/jobs/large_action

## Purpose
The with/without run (convention C8) for a plant or load too large for "rate times quantity", meaning above 1% of its zone's demand in any hour. It answers: without this plant, what would the rest of the grid have had to do, given how much each plant group and border could still move?

## Inputs
The window's raw files (the model is rebuilt in memory), a zone, and a CSV of hourly or finer `timestamp,kwh` for generation or load.

## Outputs
JSON: saving (or emissions caused) in kg and g/kWh, the rate-times-quantity figure beside it, the difference, the share of the action that ran into limits and was passed on, the share placed beyond any observed headroom, and the share placed on components that have no cap.

## How to run and test
`python -m services.jobs.large_action --raw data/raw/2026-11 --start 2026-11-01T00:00Z --hours 720 --with-elexon --zone Germany --generation plant.csv`; tests: `python -m pytest -q services/jobs/large_action`.

## Depends on
`data/sources/*`, `data/registry`, `layers/*` (the calculation is `layers/marginal.large_action`), `features/impact`, and the CSV reader of `services/jobs/statement`.

## How it fails
Stops when the zone is not modelled or the file cannot be read. Headroom is taken from each plant group's, border's and storage's observed range in the window, not from plant capacities or outages, so a plant that never moved in the window looks immovable; whatever cannot be placed within known headroom is placed by learned shares and reported as `share_beyond_known_headroom`. Storage is capped at the largest net discharge or charge seen in the window. Unreported generation and flows from outside the model are not capped; `share_on_uncapped_components` reports how much went there. Batteries as the action itself are not handled here yet. Does not model new build or retirements (long-run effect).

## Data freshness
As fresh as the raw files of the window.

## Owner and status
Vivek (owner). Built 13 Dec 2026, method 1.1. On November 2026 data a 5,000 MW solar plant in Germany differs from the rate method by under 0.1% and a 20,000 MW one by 2.6%; about a third of either lands on uncapped components, so treat very large results as indicative.

# services/jobs/build_month

## Purpose
Wires the layers together: build one window (a month) for all zones, write results, the gap register and an evidence-log entry.

## Inputs
Raw files folder, window start, hours, country codes; `--fetch` to download first; `--with-elexon` to model Great Britain from Elexon data.

## Outputs
`carbon.json`, `gaps.json`, `grid.json`, `evidence_log.jsonl` in the output folder; with `--served`, the window folder the API reads (`data/served/<window>`); and (with `--web`) in `apps/web/data`.

## How to run and test
`python -m services.jobs.build_month --raw data/raw/2026-11 --start 2026-11-01T00:00Z --hours 720 --out out/2026-11 --web apps/web/data --fetch`; test: `python -m pytest -q services/jobs/build_month`.

## Depends on
Everything below it: `data/sources`, `data/registry`, `layers`, `features`, `shared`.

## How it fails
Stops on `IngestError` (bad source data) or `ConservationError` (carbon does not balance); nothing is written in either case. The `refresh` workflow runs it daily for the last 30 full days.

## Data freshness
One run per window; the web page shows a stale banner when the build is over 45 days old.

## Owner and status
Vivek (owner). Built 11 Dec 2026 as part of method v1.0; tested on 26 European zones for November 2026.

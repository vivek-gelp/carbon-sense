# services/research/three_month_check

## Purpose
A study, not product code: does the method behave the same from month to month? It puts the headline numbers of several built windows side by side. Findings are in `results.md`.

## Inputs
Folders written by `services/jobs/build_month` (`carbon.json` in each).

## Outputs
A Markdown table on standard output. Nothing is published from here.

## How to run and test
Build each month, then `python -m services.research.three_month_check out/2026-09 out/2026-10 out/2026-11`. Test: `python -m pytest -q services/research/three_month_check`.

## Depends on
Only the JSON written by the build job. Imports nothing from the product and nothing imports it.

## How it fails
Stops with a file or key error when a folder is not a built window. It compares, it does not judge: reading the table is a person's job.

## Data freshness
`results.md` was run on 13 Dec 2026 with data fetched that day for September and October and on 12 Dec for November.

## Owner and status
Vivek (owner). Study done for September to November 2026; repeat when a method version changes.

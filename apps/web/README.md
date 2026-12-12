# apps/web

## Purpose
The one public screen: system tiles, hourly chart per zone (footprint with its range, and the marginal rate), all-zones table, the gap register and a 'check it yourself' section. Static files, no build step, no third-party calls.

## Inputs
`data/carbon.json`, `data/gaps.json`, `data/evidence_log.jsonl` written by the job.

## Outputs
A web page.

## How to run and test
`python -m http.server -d apps/web 8000`; test: `python -m pytest -q apps/web` (the browser test needs node with playwright and is skipped without it).

## Depends on
Only its data files.

## How it fails
If a data file is missing the page shows the error text instead of numbers. Old data shows a yellow banner.

## Data freshness
Shows the window and build date at the top.

## Owner and status
Vivek (owner). Built 11 Dec 2026 as part of method v1.0; tested on 26 European zones for November 2026. Not deployed yet.

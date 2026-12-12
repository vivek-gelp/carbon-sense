# features/gaps

## Purpose
The public gap register: per zone its status, data tier, range and confidence grade; every assumed number with its basis; the list of known gaps with what would close each. Switch: `ENABLED`.

## Inputs
`Balance`, the low, central and high traces, `Marginal`, the boundary registry.

## Outputs
A dict written by the job as `gaps.json` and shown on the web page.

## How to run and test
`python -m pytest -q features/gaps`

## Depends on
`layers/*`, `data/registry`, `shared/method`.

## How it fails
A gap that is not in `KNOWN_GAPS` is not shown: add it in the same change that introduces the assumption. Grades come only from band width (A under 10%, B under 20%, C under 35%, D under 60%, else E).

## Data freshness
Rebuilt with every run.

## Owner and status
Vivek (owner). Built 11 Dec 2026 as part of method v1.0; tested on 26 European zones for November 2026.

# api

## Purpose
The hosting adapter only. Vercel looks for Python functions in a root folder called `api`, so `index.py` must sit here; it turns the host's request into a call to `apps.api.handle` and holds no logic.

## Inputs
HTTP requests routed by `vercel.json` (`/v1/*` and `/mcp`). Environment settings `CARBON_SENSE_API_TOKENS` and optionally `CARBON_SENSE_DATA`.

## Outputs
The JSON that `apps/api` returns.

## How to run and test
Covered by `python -m pytest -q apps/api` (the adapter is exercised by `test_hosted_adapter`). Locally use `python -m apps.api`.

## Depends on
`apps/api`.

## How it fails
If the built data is not in the deployment, every data route answers 503. Without tokens configured every route but `/v1/health` answers 401.

## Data freshness
None of its own; see `apps/api`.

## Owner and status
Vivek (owner). Built 12 Dec 2026.

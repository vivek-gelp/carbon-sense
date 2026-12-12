# apps/api

## Purpose
The live read API and MCP endpoint. Carbon Sense collects European hourly generation and cross-border flows once and computes carbon from them; other products (renewables-globe, open-re-forecast, plant-ledger, power-paper-trade) read both here instead of downloading or copying them again.

## Inputs
Window folders under `data/served/` (or `CARBON_SENSE_DATA`), each written by `services/jobs/build_month.py --served`: `carbon.json`, `gaps.json`, `grid.json`. `CARBON_SENSE_API_TOKENS`: comma-separated bearer tokens (environment setting, never in the repo).

## Outputs
JSON over HTTP. `GET /v1/zones`, `GET /v1/carbon-intensity?zone=&start=&end=` (contract `carbon-intensity/v1`), `GET /v1/grid-data?zone=&start=&end=` (contract `grid-data/v1`), `GET /v1/gaps`, `GET /v1/health`, and `POST /mcp` with the tools `list_zones`, `get_carbon_intensity`, `get_grid_data`, `get_gaps`. Times are UTC; at most 62 days per request; default is the last 24 hours held. Where windows overlap, the later-starting one is served.

## How to run and test
`CARBON_SENSE_API_TOKENS=dev python -m apps.api 8010`, then `curl -H "Authorization: Bearer dev" "http://127.0.0.1:8010/v1/carbon-intensity?zone=Germany"`. Tests: `python -m pytest -q apps/api`. Hosted entry: `/api/index.py` with `vercel.json` (written, not deployed or tested on a host).

## Depends on
Only its data files and the standard library. It does not import the layers: it serves what the job built.

## How it fails
Closed by default: with no token configured, or a wrong one, every read returns 401 (the source's republication terms are not confirmed, so the API is for our own products until they are). 503 when no window is built; 400 for a bad time or too long a range; 404 for an unknown zone. Errors never include internals. Stateless MCP: one JSON-RPC message per POST, no batches, no server-sent stream.

## Data freshness
As fresh as the newest window. The `refresh` workflow rebuilds the last 30 full days daily and publishes them on the `served-data` branch; every response carries `generated_at` and `state` (preliminary).

## Owner and status
Vivek (owner). Built 12 Dec 2026; runs locally; not hosted yet.

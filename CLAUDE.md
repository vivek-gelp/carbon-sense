# carbon-sense

## Purpose
The carbon of every kWh of electricity, by place and hour, worldwide: what a kWh used here carried (footprint) and what one more or one less kWh changes (impact). Open method, deterministic math, every data gap published. Spec: `docs/spec.md`. Method: `docs/methodology.md`.

## Stack
Python 3.12+, numpy only for the engine. Static web page in `apps/web` (no build step). Read API and MCP endpoint in `apps/api` (standard library only). Later: own database (one per product), scheduled runs in GitHub Actions. No AGPL code (PyPSA-Earth, Electricity Maps contrib excluded; do not copy from them).

## Layout and folder rules
`data/sources/<source>` and `data/registry` -> `layers/<layer>` -> `features/<feature>` -> `apps/<app>`, plus `services/jobs/<job>`, `services/research/<study>`, `shared/method` and `api/` (hosting adapter only). Folder map and data flow: `docs/architecture.md`.
- Dependencies run one way. `shared` may be used by all; `services/jobs` wires everything together.
- Import a folder only through its `__init__.py`, never a module inside it.
- A feature can be removed by deleting its folder; each has an `ENABLED` switch. Features do not import each other.
- Tests and sample data live in the folder they test. Shared hand-computable grids are in the root `conftest.py`.
- Every unit folder has a README with: Purpose; Inputs; Outputs; How to run and test; Depends on; How it fails; Data freshness; Owner and status. Update it in the same change as the code.

## Run and test
```
pip install -e ".[dev]"
python -m pytest -q
ruff check .
python scripts/check_readmes.py
python scripts/check_imports.py
python -m services.jobs.build_month --raw data/raw/2026-11 --start 2026-11-01T00:00Z --hours 720 --out out/2026-11 --web apps/web/data --served data/served/2026-11 --with-elexon --fetch
python -m services.jobs.statement buyer --window out/2026-11 --zone Germany --meter services/jobs/statement/samples/synthetic_factory_meter_15min.csv
python -m services.jobs.large_action --raw data/raw/2026-11 --start 2026-11-01T00:00Z --hours 720 --with-elexon --zone Germany --generation plant.csv
python -m http.server -d apps/web 8000
CARBON_SENSE_API_TOKENS=dev python -m apps.api 8010      # live API and MCP, reads data/served
```

## Method rules (these are the product)
- Two ledgers, never mixed: footprint (sums exactly to chimney emissions) and impact (marginal). Impact is never netted against footprint (C10).
- The run stops if carbon does not balance (conservation residual above 1e-9).
- Never fill a gap silently. Every assumed number lives in `shared/method` or `data/registry` with its basis and appears in the public gap register (`features/gaps`). A new assumption is added to `KNOWN_GAPS` in the same change.
- Any change to a constant, convention or algorithm bumps `METHOD_VERSION` and gets a note in `docs/decisions/`.
- Results are preliminary, then final; a final record never changes; corrections are restatements (C9). Every published result is appended to the evidence log.
- Outputs are called ratings and impact statements, not credits or offsets.
- Same inputs, same method version, same output, bit for bit.

## Build rules
- Fewer, larger pull requests and few pushes (Vivek, 11 Dec 2026); drafts, reviewed before merge.
- Every parser and calculation has tests on real sample files or hand-worked cases; one smoke test per screen; a bug fix starts with a failing test.
- Raw data kept untouched with fetch date, URL and hash; validate on ingest and stop on failure; every output shows source and as-of date; stale data must look stale.
- Secrets only in environment settings. Customer meter data never goes in the repo.
- One owner per dataset: this repo collects European hourly generation and flows once and serves them, with the carbon results, through `apps/api` (HTTP and MCP) under the contracts in `docs/contracts/`. Other products (renewables-globe, open-re-forecast, plant-ledger, power-paper-trade) are separate repos and databases: never copy their code or keep copies of their data, and they read ours from the API.
- The API is closed without a token until the source's republication terms are confirmed.
- `main` holds code, samples and one frozen month for the page; live built data is only on the `served-data` branch, written by the `refresh` workflow and hosted from there. Never commit `data/served/` or raw data to main.
- The review thread passes a pull request before it merges.
- Decisions a later session would have to ask again go in `docs/decisions/`.

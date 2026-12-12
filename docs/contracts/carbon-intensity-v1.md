# Contract: carbon-intensity/v1

Served by `apps/api`. A change to a field is a new version (`v2`), never an edit in place.

`GET /v1/carbon-intensity?zone=Germany&start=2026-11-03T00:00Z&end=2026-11-04T00:00Z` with `Authorization: Bearer <token>`. MCP tool: `get_carbon_intensity` with the same arguments. `start` and `end` are UTC (ISO or unix seconds), `end` exclusive, at most 62 days; with neither, the last 24 hours held.

| Field | Meaning |
|---|---|
| `contract`, `zone`, `unit` | `carbon-intensity/v1`; zone name as in `/v1/zones`; g CO2 per kWh, direct, at grid level |
| `method_version` | e.g. `carbon-method/1.0.0` |
| `state` | list of states of the windows used: `preliminary`, `final`, `restatement` |
| `generated_at`, `source` | when each window was built; where the input data came from |
| `confidence_grade` | A to E for the zone (see `/v1/gaps`) |
| `hour_start_unix` | start of each hour, UTC |
| `consumption` | footprint intensity of power consumed in the zone |
| `low`, `high` | bounding range of `consumption` |
| `production` | intensity of the zone's own generation |
| `marginal_up` | impact rate: g CO2 caused by one more kWh needed |

`GET /v1/zones` lists zones with status (modelled or not, with the reason), grade, window-average intensity and range, and the windows held. `GET /v1/gaps` returns the gap register.

Rules for consumers: show `state`, the range and the grade beside a value; never add an impact number to a footprint number; store our zone name as a key; do not copy the method code or keep your own copy of the series beyond a cache.

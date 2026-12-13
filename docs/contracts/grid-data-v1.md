# Contract: grid-data/v1

The cleaned hourly energy data Carbon Sense owns for the zones it models. One owner per dataset: other products read it here instead of fetching the source again. A change to a field is a new version.

`GET /v1/grid-data?zone=Germany&start=...&end=...` with `Authorization: Bearer <token>`. MCP tool: `get_grid_data`. Same time rules as `carbon-intensity/v1`.

| Field | Meaning |
|---|---|
| `contract`, `zone`, `unit` | `grid-data/v1`; MW, hourly mean, UTC |
| `source`, `state` | origin of the data; `preliminary` (the source revises recent days) |
| `hour_start_unix` | start of each hour, UTC |
| `generation` | one series per fuel group, source's names (e.g. `Solar`, `Wind onshore`, `Fossil gas`); a fuel absent from the zone is omitted. For the United Kingdom the source reports one wind figure (onshore and offshore together, transmission-metered only); it is served under `Wind offshore` until a versioned change adds a plain wind group |
| `unobserved_generation` | supply the source does not report, inferred from the balance (never hidden) |
| `consumption` | load including network losses, from the balance |
| `storage_charge`, `storage_discharge` | pumped storage and batteries |
| `net_import` | one series per neighbour, positive = into the zone; neighbours outside the model are included |
| `not_modelled` | zones the source could not support in the latest window, with the reason |

Each hour, generation + unobserved + discharge + net imports = consumption + charging (to rounding). Values are integers.

Not in v1: prices, forecasts, capacity, plant-level data, sub-hourly steps. The source's terms for republication are not confirmed, so access is by token for our own products only.

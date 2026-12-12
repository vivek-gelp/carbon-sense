# Contract: carbon-intensity/v1 (proposal, not yet served)

The shape other products (renewables-globe, open-re-forecast, plant-ledger) will pull. Today it is the file `carbon.json` written by `services/jobs/build_month.py`; an HTTP API will serve the same fields. A change to a field is a new version (`v2`), never an edit in place.

`GET /v1/carbon-intensity?zone=Germany&start=...&end=...`

| Field | Meaning |
|---|---|
| `meta.method_version` | e.g. `carbon-method/1.0.0` |
| `meta.state` | `preliminary`, `final` or `restatement` |
| `meta.source`, `meta.raw_files`, `meta.generated_at`, `meta.payload_sha256` | provenance and fingerprint |
| `first_hour_unix`, `meta.hours` | hourly series start (UTC) and length |
| `hourly[zone].consumption` | footprint intensity, g CO2/kWh consumed, direct |
| `hourly[zone].low`, `.high` | range from the bounding runs |
| `hourly[zone].production` | intensity of the zone's own generation |
| `hourly[zone].marginal_up` | impact rate, g CO2 per extra kWh needed |
| `zones[]` | window averages per zone, with `confidence_grade`, `unobserved_share`, `import_share`, `origin` |

Rules for consumers: always show `state`, the range and the grade beside a value; never add an impact number to a footprint number; store our zone name as a key, do not copy the method code.

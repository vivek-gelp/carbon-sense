# One owner per dataset; live API and MCP brought forward (12 Dec 2026)

Vivek: "Why do we need copies of the data? Can we not share the data through a API or MCP?" and, to bringing the live API and MCP step forward in each build, "Yes do that".

Decision: the product that collects a dataset stores it once and serves it. Carbon Sense owns European hourly generation, storage and cross-border flows (contract `grid-data/v1`) and the carbon results (`carbon-intensity/v1`), served by `apps/api` over HTTP and MCP. Other products, including power-paper-trade (Germany first), read from here.

How it is built for now:
- No database yet. The job writes one folder per window under `data/served/`; the API reads those files. A daily workflow rebuilds the last 30 full days and publishes them on the `served-data` branch. Move to this product's own database when history grows past a few windows or finer steps are needed.
- Closed by default: bearer tokens from an environment setting. Reason: Energy-Charts' terms for republication are not confirmed, so the API serves our own products only until they are.
- The source answers 404 for some countries in some windows (Denmark, Dec 2026) and rate-limits (429). A 404 is recorded and the zone is published as not modelled; a 429 is retried with a long back-off.

Open: hosting (the entry for a Vercel function is written but not deployed); who issues tokens; the refresh workflow has run by hand locally but not yet in GitHub Actions (it can only run once it is on main).

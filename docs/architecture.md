# Architecture: folder map and data flow

```
source websites            data/sources/energy_charts   Europe: generation by fuel, load, storage, border flows
(raw files kept             data/sources/elexon          Great Britain: the same from its own market operator
 untouched, not in git)     data/registry                assumed intensities for neighbours outside the model
        |                          |  GridState (shared/method)
        v                          v
                           layers/balance      M1  hourly energy balance; which zones can be modelled
                           layers/emissions    M2  chimney emissions per zone and hour
                           layers/tracing      M3-M8  carbon through wires and storage; conservation check; origin
                           layers/marginal     M9  marginal rate (impact) and the independent audit
                                   |
                                   v
                           features/footprint     consumer footprint under three rulebooks
                           features/impact        plant, battery and load-shift savings
                           features/gaps          public gap register
                           features/evidence_log  hash-chained log of published results
                                   |
                                   v
                           services/jobs/build_month   wires it together for one window; writes built files
                           services/jobs/statement     buyer report and impact statement from hourly meter files
                           services/jobs/large_action  with/without run for plants and loads above 1% of zone demand
                           services/research/three_month_check   study: same method on three months
                                   |
              +--------------------+--------------------+
              v                                         v
      apps/web (static page)                    apps/api (HTTP + MCP)  <-  api/ (hosting adapter)
      reads apps/web/data                       reads data/served/<window>
```

Rules: imports run only downward in this picture; a folder is imported through its `__init__.py`; features do not import each other; `shared/method` holds every constant and convention and may be imported by all. `scripts/check_imports.py` and `scripts/check_readmes.py` enforce this in CI.

Branches: `main` holds code, samples and one frozen month for the page. The `refresh` workflow builds the last 30 full days daily and force-pushes `served-data` (= main + live built files), which is the branch that is hosted. `main` is never written by a job.

Other products read Carbon Sense only through `apps/api` under `docs/contracts/` (`carbon-intensity/v1`, `grid-data/v1`); nothing here imports another product's code.

Where things go: a new data source is a folder in `data/sources/`; a new calculation step is a layer; something a user sees or receives is a feature; a scheduled or one-shot run is a folder in `services/jobs/`; a one-off study is a folder in `services/research/`; decisions go in `docs/decisions/`.

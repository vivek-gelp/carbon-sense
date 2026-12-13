# A second source for Great Britain; built data lives on the served-data branch (12 Dec 2026)

**Great Britain from Elexon.** Energy-Charts has no usable load or generation for the United Kingdom, so v1.0 published it as not modelled. `data/sources/elexon` reads the market operator's own half-hourly data (no key) and `merge_states` puts it into the same grid: one zone, one source. The zone keeps the name "United Kingdom" because that is what neighbours' flow data calls it; it covers Great Britain, and Northern Ireland stays outside the model. No method constant or algorithm changed, so the method version stays `carbon-method/1.0.0`; November was rebuilt and logged as a new evidence-log entry. New published gaps: transmission-level view only (rooftop solar and small wind appear as lower demand), Northern Ireland. Elexon's reuse terms are to be confirmed before public launch, like Energy-Charts'.

This is the pattern for every further region: a new folder in `data/sources/`, mapped to the method's fuel groups, merged by zone.

**Built data out of main** (review thread, folder audit). `main` holds code, samples and one frozen month for the page. The daily `refresh` workflow builds the last 30 full days and force-pushes `served-data` (main plus `data/served/latest` and the page's live data); that branch is what gets hosted. The evidence log is carried forward from the previous published build so the chain is not reset each day.

**Jobs are folders.** `services/jobs/<job>/` with its own README (`build_month`, `statement`); one-off studies go in `services/research/<name>/`.

**Hosting** (Vivek, 12 Dec: "host it on vercel"). One Vercel project serves the static page and the API function from the `served-data` branch. The API stays token-only until source terms are confirmed.

Added 13 Dec 2026 (review): the `served-data` branch is force-pushed every day, so its git history is not an archive. The record of what was published is the evidence log, which the job carries forward on every run. Elexon's single `WIND` figure covers onshore and offshore wind; it is labelled `Wind offshore` in grid-data/v1 (no carbon effect) and the contract says so.

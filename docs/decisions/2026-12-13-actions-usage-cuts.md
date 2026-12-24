# Fewer GitHub Actions minutes (13 Dec 2026)

On 13 Dec 2026 GitHub stopped starting jobs on Vivek's account (payment or spending limit), across all his private repos. He approved the no-cost cuts ("GitHub go ahead", relayed by the limits thread). The repository stays private.

For this repo:
- `ci.yml` runs on pull requests only, not again on main after the merge. Main only receives reviewed pull requests whose head was tested.
- A newer push to the same pull request cancels the older run.
- Changes that touch only `docs/**` or Markdown files do not start a run. A pull request with only such files therefore shows no test check; that is expected.
- A small `readmes.yml` job runs only `scripts/check_readmes.py` when any Markdown file changes, so a README that loses one of its eight headings is still caught.
- Because main is no longer tested after a merge, update the branch from main before merging, so the tested head equals what lands.
- pip downloads are cached.
- `refresh.yml` stays at one scheduled run a day; its time limit drops from 30 to 12 minutes (runs take 4 to 6).

Reverse by restoring the `push` trigger in `ci.yml` once the account has headroom.

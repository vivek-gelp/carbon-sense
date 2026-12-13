# apps/web

## Purpose
The one public screen: system tiles, hourly chart per zone (footprint with its range, and the marginal rate), all-zones table, the gap register and a 'check it yourself' section. Static files, no build step, no third-party calls. Look: Copper busbar, recorded in `DESIGN.md` at the repository root.

## Inputs
`data/carbon.json`, `data/gaps.json`, `data/evidence_log.jsonl` written by the job. `tokens.json` holds the design tokens; `tokens.css` is generated from it (design-directions skill, `scripts/tokens_build.py tokens.json --out tokens.css`) and must not be edited by hand. `fonts/` holds Fira Sans (SIL Open Font License).

## Outputs
A web page.

## How to run and test
`python -m http.server -d apps/web 8000`; test: `python -m pytest -q apps/web` (the browser test needs node with playwright and is skipped without it).

## Depends on
Only its data files, its tokens and its fonts.

## How it fails
If a data file is missing the page shows the error text instead of numbers. Old data shows a yellow banner.

## Data freshness
Shows the window and build date at the top.

## Owner and status
Vivek (owner). Built 11 Dec 2026 as part of method v1.0; tested on 26 European zones for November 2026. Not deployed yet. Design review 13 Dec 2026 (Vivek's design-review skill): 7 must-fix items found and fixed (text and inputs at 16 px, visible field borders, no sideways scroll at 320 px, chart drawn at the screen's real width, gap tables stack on phones, zone names stay in view, labels on chart and scroll areas). Look applied 13 Dec 2026: Copper busbar, chosen by Vivek from three rendered options; range bands in the zone and gap tables, section links in the header, light theme only. Open: the page is still one long sheet; a dark theme needs its own rendered option.

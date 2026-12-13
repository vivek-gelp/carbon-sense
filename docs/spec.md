# Carbon Sense: version 1 spec

## Problem
A company that reports or reduces electricity emissions today multiplies a year of kWh by one annual national factor and nets annual certificates against it. That number does not say what the power actually carried in the hours it was used, and a "saving" claimed with it does not say what really changed on the grid. Buyers, plant owners and regulators have no shared, checkable number per kWh, place and hour.

## Product
One open, deterministic calculation of the carbon of every kWh, by place and hour, worldwide in ambition:
1. Footprint: g CO2 per kWh consumed, per zone and hour, traced through borders and storage.
2. Impact: g CO2 changed per extra kWh needed or supplied (marginal), per zone and hour.
3. A public gap register: where the data is thin, what was assumed instead, and how wide the resulting range is.
4. An evidence log: every published result fingerprinted in an append-only chain.

Users, in order (Vivek, 11 Dec 2026: both sides, buyer side first): electricity buyers who must report or want hourly matching; then plant, storage and flexible-load owners who want an impact statement.

## Version 1 (this repo today)
- 26 European zones from one public source, hourly, one month at a time.
- Footprint with range, lifecycle beside direct, origin of power, storage carbon accounting.
- Marginal rates (reference algorithm) with an independent audit.
- Consumer footprint under three rulebooks; plant, battery and load-shift impact functions.
- Gap register, evidence log, one web page.
- Great Britain from a second source (Elexon); buyer report and impact statement from meter files (`services/jobs/statement`); "try your own data" on the page (12 Dec 2026).
- With/without run for large plants and loads (`services/jobs/large_action`, method 1.1, 13 Dec 2026).
- Live read API and MCP endpoint (`apps/api`) for carbon intensity and the cleaned grid data, with a daily rolling 30-day refresh (12 Dec 2026).

## Not in version 1
Tradable certificates or tokens; blockchain; nodes below country level; plant-level factors; build-margin (long-run) numbers; rulebook outputs per regulation; India and other regions; a hosted, public API (the API exists but is token-only and not deployed).

## Next milestones
1. India: five regional grids from public Grid-India / CEA data (source hosts blocked from cloud sessions so far; needs a route Vivek approves), CEA plant factors.
2. Plant-level factors (EU ETS, US CEMS) and reservoir hydro as true storage.
3. Buyer report: one customer's 15-minute meter data, three rulebooks side by side.
4. Hosting for the API and page; own database for history; public access once source terms are confirmed.
5. Sub-national nodes where operators publish them (PJM publishes five-minute nodal marginal rates).

## Done means
Tests pass, the conservation check passes on real data, the audit agrees with the reference rate within two standard errors, and the page shows the result with its gaps.

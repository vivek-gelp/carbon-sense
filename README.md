# Carbon Sense

The carbon of every kWh of electricity, by place and hour. Open method, every gap published.

Two questions, two ledgers, one grid model:

| Question | Ledger | Example answer (26 European zones, November 2026) |
|---|---|---|
| What did the kWh I used carry? | Footprint: follows power through the wires and through storage; adds up exactly to what left the chimneys | Germany 362 g/kWh (range 305 to 416), France 41, Poland 607 |
| What changes if one more kWh is needed, or one more clean kWh is made? | Impact: marginal rate | 274 g/kWh on average; an independent statistical check gives 285 ± 22 |

Status (13 Dec 2026): method v1.0 frozen in `docs/methodology.md`; engine, gap register, evidence log, web page with "try your own data", buyer report and impact statement from meter files, live API and MCP, daily refresh. 27 European zones from two public sources. Results are preliminary estimates, not official figures.

Start with `docs/methodology.md`, then `docs/architecture.md` for the folder map and `CLAUDE.md` for how to run it.

# Carbon Sense

The carbon of every kWh of electricity, by place and hour. Open method, every gap published.

Two questions, two ledgers, one grid model:

| Question | Ledger | Example answer (26 European zones, November 2026) |
|---|---|---|
| What did the kWh I used carry? | Footprint: follows power through the wires and through storage; adds up exactly to what left the chimneys | Germany 362 g/kWh (range 305 to 416), France 41, Poland 607 |
| What changes if one more kWh is needed, or one more clean kWh is made? | Impact: marginal rate | 274 g/kWh on average; an independent statistical check gives 285 ± 22 |

Status (11 Dec 2026): method v1.0 frozen in `docs/methodology.md`; engine, monthly job, gap register, evidence log and one web page built; 52 tests. Europe only so far (one public source). Results are preliminary estimates, not official figures.

Start with `docs/methodology.md`, then `CLAUDE.md` for how to run it.

# Marginal rate: learned response shares, not assumed plant costs (11 Dec 2026)

Methodology v2 planned a plant-level merit-order model for M9. Critique pass 4 dropped it for v1.0.

Why: plant costs, outages and bids are not public for most of the world, so a cost model would be built on the largest undisclosed assumption in the product. The reference algorithm instead learns from each zone's own history how supply responds to one more kWh of need, limits that by hourly headroom, solves all zones together and values storage backward in time (`layers/marginal`). A pooled regression that shares none of those steps audits it.

Evidence: Europe, Nov 2026: reference 274 g/kWh, audit 285 ± 22 at 24 hours; same-hour 179 against audit 160 ± 4 at 1 hour. Per-zone regressions were tried and rejected as noise for small zones.

Also decided: unobserved generation takes the zone's observed intensity that hour (C5 neutral), with the band running from zero to the fossil mix.

Revisit when operators publish marginal units, or for large actions (C8), which need a with/without dispatch run.

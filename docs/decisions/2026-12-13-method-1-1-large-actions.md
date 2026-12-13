# Method 1.1: with/without run for large actions (13 Dec 2026)

Convention C8 already said actions above 1% of zone demand need a with/without run; version 1.0 only refused them. Version 1.1 adds the run (`layers/marginal.large_action`, job `services/jobs/large_action`).

Choice: reuse the reference algorithm's learned shares and thresholds and add capacity. Each responding component takes its share only up to its remaining headroom; the rest is passed on. This keeps one algorithm: for a small action it reproduces the marginal rate exactly (upward), so there is no jump at the 1% line. A full dispatch model was again not used, for the same reason as in v1.0 (plant costs are not public).

Limits, published with every result: headroom is the observed range in the window, not nameplate capacity; downward runs value stored energy with the upward run's carbon value (within about 3% of the downward rate); batteries and long-run (new build) effects are not covered.

Finding on November 2026: in Germany even a 20,000 MW solar plant differs from rate × quantity by about 1%, because gas, coal, storage and six borders share the response. The run matters more in small or constrained zones.

`METHOD_VERSION` is now `carbon-method/1.1.0`. No 1.0 output changes; the fingerprint of rebuilt windows changes because the version string is part of the record.

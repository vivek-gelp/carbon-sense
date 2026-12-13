# Method 1.1: with/without run for large actions (13 Dec 2026)

Convention C8 already said actions above 1% of zone demand need a with/without run; version 1.0 only refused them. Version 1.1 adds the run (`layers/marginal.large_action`, job `services/jobs/large_action`).

Choice: reuse the reference algorithm's learned shares and thresholds and add capacity. Plant groups, borders and storage take their share only up to their remaining headroom; the rest is passed on. Unreported generation and flows from outside the model have nothing observed to cap them by, so they stay uncapped and the share of the action placed on them is reported (`share_on_uncapped_components`) and listed in the gap register (review, 13 Dec). This keeps one algorithm: for a small action it reproduces the marginal rate exactly (upward), so there is no jump at the 1% line. A full dispatch model was again not used, for the same reason as in v1.0 (plant costs are not public).

Limits, published with every result: headroom is the observed range in the window, not nameplate capacity; downward runs value stored energy with the upward run's carbon value (within about 3% of the downward rate); batteries and long-run (new build) effects are not covered.

Finding on November 2026 (27 zones): a 5,000 MW solar plant in Germany differs from rate × quantity by under 0.1% (1% of it redirected by limits); a 20,000 MW one by 2.6% (8% redirected). In both, about a third of the action ends up on the two uncapped components once the chain through neighbouring countries is followed. So the with/without figure for very large actions is not yet much firmer than the rate method; it becomes so when the unreported share is closed. The run matters more in small or storage-led zones (Austria in the sample data: 72% of an 8,000 MW action is redirected).

`METHOD_VERSION` is now `carbon-method/1.1.0`. No 1.0 output changes; the fingerprint of rebuilt windows changes because the version string is part of the record.

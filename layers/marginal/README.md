# layers/marginal

## Purpose
M9: the marginal emission rate, which answers 'what changes if one more or one less kWh is needed here, this hour'. Reference algorithm: constrained marginal tracing (learned response shares, hourly headroom limits, all zones solved together, storage valued backward in time). Includes the independent pooled statistical audit.

## Inputs
`Balance`, `Trace`, fuel factors, unobserved factor, boundary intensities.

## Outputs
`Marginal`: up and down rates, same-hour rate, carbon value of stored energy, learned shares. `pooled_audit()`: system-wide avoided g per kWh of wind and solar at 1, 6 and 24 hours with standard errors.

## How to run and test
`python -m pytest -q layers/marginal`

## Depends on
`layers/balance`, `layers/tracing`, `shared/method`.

## How it fails
Shares are learned from one window of history, so small zones are noisy; plant costs and outages are not used. The job publishes the audit beside the result; a gap wider than two standard errors must be explained before a result is called final.

## Data freshness
Follows the source.

## Owner and status
Vivek (owner). Built 11 Dec 2026 as part of method v1.0; tested on 26 European zones for November 2026.

# shared/method

## Purpose
The frozen method constants: version, default emission factors with their basis, bands, the ten fixed conventions (C1 to C10), data tiers, the `GridState` container every source must return, and the content hash used for fingerprints.

## Inputs
None. Values are constants with their basis written beside them.

## Outputs
`METHOD_VERSION`, `FUEL_DEFAULTS`, `FLAT_DEFAULTS`, `LIFECYCLE`, `CONVENTIONS`, `TIERS`, `GridState`, `direct_factor()`, `lifecycle_factor()`, `content_hash()`.

## How to run and test
`python -m pytest -q shared/method`

## Depends on
numpy only. Every other folder may import this one.

## How it fails
A fuel name with no factor is treated as zero-carbon only if it is in the known clean list; an unknown fossil name raises in `layers/emissions`. Changing any constant here changes results, so it needs a new `METHOD_VERSION` and a decision note.

## Data freshness
Constants. IPCC 2006 fuel carbon values; efficiencies are assumed and listed in the public gap register.

## Owner and status
Vivek (owner). Built 11 Dec 2026 as part of method v1.0; tested on 26 European zones for November 2026.

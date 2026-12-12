# features/evidence_log

## Purpose
M13: an append-only, hash-chained log of every published result. Each entry commits to the previous one, so a later edit or removal is detectable by anyone. Switch: `ENABLED`.

## Inputs
Kind, payload SHA-256, time, state (preliminary, final, restatement), note.

## Outputs
A JSON-lines file; `verify()` returns the root hash or the first broken entry.

## How to run and test
`python -m pytest -q features/evidence_log`

## Depends on
Standard library only.

## How it fails
The chain proves the file was not changed after the fact; it does not prove the inputs were right. Whoever holds the file could rewrite the whole chain, so the root hash must also be published somewhere we do not control (to do: public timestamping). No blockchain in v1, see docs/decisions.

## Data freshness
Appended on every job run.

## Owner and status
Vivek (owner). Built 11 Dec 2026 as part of method v1.0; tested on 26 European zones for November 2026.

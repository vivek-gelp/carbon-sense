# No blockchain in version 1; signed, hash-chained public log instead (11 Dec 2026)

Vivek's first idea was a blockchain for trust. Recommendation recorded here; Vivek has not objected but has not explicitly confirmed.

Why not: a chain proves a record was not changed, not that the meter or the method was right (the oracle problem); double counting is prevented by registries, not ledgers; tokenised credits (Toucan, KlimaDAO) damaged trust; India taxes virtual digital assets at 30%.

Instead: every result is fingerprinted and appended to a hash-chained log (`features/evidence_log`), inputs are kept with their hashes, the method is open and deterministic so anyone can recompute. To do: publish the log root to an independent public timestamp so we cannot rewrite it ourselves.

Revisit if a buyer or regulator asks for on-chain anchoring.

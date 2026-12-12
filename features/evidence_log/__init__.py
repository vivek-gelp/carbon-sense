"""M13: an append-only, hash-chained evidence log. Each entry commits to the one before it, so any later
edit breaks every hash after it. The latest hash (the root) is published; anyone can re-verify the file."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ENABLED = True
GENESIS = "0" * 64


def _digest(entry: dict) -> str:
    body = {k: entry[k] for k in ("seq", "prev", "kind", "state", "payload_sha256", "recorded_at", "note")}
    return hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def read(path: str | Path) -> list[dict]:
    p = Path(path)
    return [json.loads(line) for line in p.read_text().splitlines() if line.strip()] if p.exists() else []


def append(path: str | Path, kind: str, payload_sha256: str, recorded_at: str, state: str = "preliminary", note: str = "") -> dict:
    """state: 'preliminary', 'final' or 'restatement' (C9). Entries are never edited or removed."""
    if state not in ("preliminary", "final", "restatement"):
        raise ValueError(state)
    entries = read(path)
    entry = {"seq": len(entries), "prev": entries[-1]["hash"] if entries else GENESIS, "kind": kind, "state": state,
             "payload_sha256": payload_sha256, "recorded_at": recorded_at, "note": note}
    entry["hash"] = _digest(entry)
    with open(path, "a") as f:
        f.write(json.dumps(entry, sort_keys=True) + "\n")
    return entry


def verify(path: str | Path) -> tuple[bool, str]:
    """Returns (ok, root hash or the reason it failed)."""
    prev = GENESIS
    entries = read(path)
    for i, e in enumerate(entries):
        if e.get("seq") != i or e.get("prev") != prev or _digest(e) != e.get("hash"):
            return False, f"entry {i} does not match the chain"
        prev = e["hash"]
    return True, prev

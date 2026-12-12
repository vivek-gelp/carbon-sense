import json

import pytest

from features.evidence_log import GENESIS, append, read, verify


def test_chain_builds_and_verifies(tmp_path):
    p = tmp_path / "log.jsonl"
    a = append(p, "window-build", "aa", "2026-12-11T00:00:00Z")
    b = append(p, "window-build", "bb", "2026-12-12T00:00:00Z", state="restatement", note="new factors")
    assert a["prev"] == GENESIS and b["prev"] == a["hash"] and b["seq"] == 1
    assert verify(p) == (True, b["hash"])
    assert verify(tmp_path / "missing.jsonl") == (True, GENESIS)


def test_editing_an_old_entry_is_detected(tmp_path):
    p = tmp_path / "log.jsonl"
    for d in ("aa", "bb", "cc"):
        append(p, "window-build", d, "2026-12-11T00:00:00Z")
    rows = read(p)
    rows[1]["payload_sha256"] = "ee"
    p.write_text("\n".join(json.dumps(r) for r in rows) + "\n")
    ok, why = verify(p)
    assert not ok and "entry 1" in why


def test_removing_an_entry_is_detected(tmp_path):
    p = tmp_path / "log.jsonl"
    for d in ("aa", "bb", "cc"):
        append(p, "window-build", d, "2026-12-11T00:00:00Z")
    p.write_text("\n".join(p.read_text().splitlines()[1:]) + "\n")
    assert verify(p)[0] is False


def test_unknown_state_is_refused(tmp_path):
    with pytest.raises(ValueError):
        append(tmp_path / "log.jsonl", "window-build", "aa", "now", state="deleted")

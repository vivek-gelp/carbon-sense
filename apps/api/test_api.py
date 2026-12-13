import json
from pathlib import Path

import pytest

from apps.api import TOOLS, handle
from services.jobs.build_month import main

SAMPLES = Path(__file__).parents[2] / "data/sources/energy_charts/samples"
AUTH = {"Authorization": "Bearer t0ken"}
T0 = 1793491200                                             # 2026-11-01T00:00Z


@pytest.fixture(scope="module")
def served(tmp_path_factory):
    """Two overlapping windows built from the real sample files: hours 0-47 and hours 24-47."""
    root = tmp_path_factory.mktemp("served")
    base = ["--raw", str(SAMPLES), "--countries", "de,fr,ch,at", "--now", "2026-12-11T00:00:00Z", "--out", str(root / "out")]
    main(base + ["--start", "2026-11-01T00:00Z", "--hours", "48", "--served", str(root / "data/a")])
    main(base + ["--start", "2026-11-02T00:00Z", "--hours", "24", "--served", str(root / "data/b")])
    return root / "data"


@pytest.fixture(autouse=True)
def env(served, monkeypatch):
    monkeypatch.setenv("CARBON_SENSE_DATA", str(served))
    monkeypatch.setenv("CARBON_SENSE_API_TOKENS", "other, t0ken")


def get(path, **q):
    return handle("GET", path, q, AUTH)


def test_closed_without_a_valid_token(monkeypatch):
    assert handle("GET", "/v1/zones")[0] == 401
    assert handle("GET", "/v1/zones", {}, {"Authorization": "Bearer wrong"})[0] == 401
    assert handle("POST", "/mcp", {}, {}, b"{}")[0] == 401
    monkeypatch.setenv("CARBON_SENSE_API_TOKENS", "")
    assert handle("GET", "/v1/zones", {}, {"Authorization": "Bearer "})[0] == 401      # no tokens configured = closed
    assert handle("GET", "/v1/health") == (200, {"ok": True})


def test_zones_lists_windows_grades_and_source():
    status, body = get("/v1/zones")
    assert status == 200 and [w["hours"] for w in body["windows"]] == [48, 24]
    assert {z["zone"] for z in body["zones"]} >= {"Germany", "France", "Switzerland", "Austria"}
    assert body["source"] and body["method_version"].startswith("carbon-method/")


def test_carbon_intensity_matches_the_built_file_and_carries_provenance(served):
    status, body = get("/v1/carbon-intensity", zone="germany", start="2026-11-01T03:00Z", end="2026-11-01T06:00Z")
    built = json.loads((served / "a/carbon.json").read_text())
    assert status == 200 and body["zone"] == "Germany"
    assert body["hour_start_unix"] == [T0 + 3 * 3600, T0 + 4 * 3600, T0 + 5 * 3600]
    assert body["consumption"] == built["hourly"]["Germany"]["consumption"][3:6]
    assert all(lo <= c <= hi for lo, c, hi in zip(body["low"], body["consumption"], body["high"], strict=True))
    assert body["state"] == ["preliminary"] and body["source"] and body["confidence_grade"]


def test_overlapping_windows_are_stitched_and_the_later_one_wins(served):
    status, body = get("/v1/carbon-intensity", zone="Germany", start="2026-11-01T22:00Z", end="2026-11-02T02:00Z")
    a = json.loads((served / "a/carbon.json").read_text())["hourly"]["Germany"]["consumption"]
    b = json.loads((served / "b/carbon.json").read_text())["hourly"]["Germany"]["consumption"]
    assert status == 200
    assert body["hour_start_unix"] == [T0 + 3600 * h for h in (22, 23, 24, 25)]          # no gap, no duplicate hour
    assert body["consumption"] == a[22:24] + b[0:2]


def test_default_is_the_last_24_hours_held():
    _, body = get("/v1/carbon-intensity", zone="France")
    assert len(body["consumption"]) == 24 and body["hour_start_unix"][-1] == T0 + 47 * 3600


def test_grid_data_balances():
    status, body = get("/v1/grid-data", zone="Germany", start="2026-11-01T00:00Z", end="2026-11-01T12:00Z")
    assert status == 200 and len(body["hour_start_unix"]) == 12
    assert "Solar" in body["generation"] and "France" in body["net_import"]
    for i in range(12):                                                                    # supply = use, to rounding
        supply = (sum(v[i] for v in body["generation"].values()) + body["unobserved_generation"][i] + body["storage_discharge"][i]
                  + sum(v[i] for v in body["net_import"].values()))
        assert abs(supply - body["consumption"][i] - body["storage_charge"][i]) <= len(body["generation"]) + len(body["net_import"]) + 3


def test_gaps_are_served():
    status, body = get("/v1/gaps")
    assert status == 200 and body["known_gaps"] and body["assumptions"]


@pytest.mark.parametrize("path,q,status", [
    ("/v1/carbon-intensity", {}, 400),
    ("/v1/carbon-intensity", {"zone": "Atlantis"}, 404),
    ("/v1/carbon-intensity", {"zone": "Germany", "start": "yesterday"}, 400),
    ("/v1/carbon-intensity", {"zone": "Germany", "start": "2026-11-02T00:00Z", "end": "2026-11-01T00:00Z"}, 400),
    ("/v1/carbon-intensity", {"zone": "Germany", "start": "2026-01-01T00:00Z"}, 400),     # too long a range
    ("/v1/secrets", {}, 404),
    ("/v1/../../etc/passwd", {}, 404),
])
def test_bad_requests(path, q, status):
    code, body = handle("GET", path, q, AUTH)
    assert code == status and "error" in body and "Traceback" not in json.dumps(body)


def test_writes_are_refused():
    assert handle("POST", "/v1/zones", {}, AUTH)[0] == 405
    assert handle("GET", "/mcp", {}, AUTH)[0] == 405


def rpc(method, params=None, mid=1):
    msg = {"jsonrpc": "2.0", "id": mid, "method": method, **({"params": params} if params else {})}
    return handle("POST", "/mcp", {}, AUTH, json.dumps(msg).encode())


def test_mcp_handshake_and_tools():
    status, body = rpc("initialize", {"protocolVersion": "2025-03-26", "capabilities": {}, "clientInfo": {"name": "t", "version": "0"}})
    assert status == 200 and body["result"]["serverInfo"]["name"] == "carbon-sense" and "tools" in body["result"]["capabilities"]
    note = {"jsonrpc": "2.0", "method": "notifications/initialized"}
    assert handle("POST", "/mcp", {}, AUTH, json.dumps(note).encode()) == (202, None)
    _, body = rpc("tools/list")
    assert [t["name"] for t in body["result"]["tools"]] == [t["name"] for t in TOOLS] == ["list_zones", "get_carbon_intensity", "get_grid_data", "get_gaps"]


def test_mcp_tool_gives_the_same_answer_as_the_api():
    args = {"zone": "France", "start": "2026-11-01T00:00Z", "end": "2026-11-01T05:00Z"}
    _, body = rpc("tools/call", {"name": "get_carbon_intensity", "arguments": args})
    assert json.loads(body["result"]["content"][0]["text"]) == get("/v1/carbon-intensity", **args)[1]
    _, body = rpc("tools/call", {"name": "get_grid_data", "arguments": args})
    assert json.loads(body["result"]["content"][0]["text"])["contract"] == "grid-data/v1"


def test_mcp_errors_are_clean():
    _, body = rpc("tools/call", {"name": "get_carbon_intensity", "arguments": {"zone": "Atlantis"}})
    assert body["result"]["isError"] is True
    _, body = rpc("tools/call", {"name": "drop_tables", "arguments": {}})
    assert body["result"]["isError"] is True
    assert rpc("resources/list")[1]["error"]["code"] == -32601
    assert handle("POST", "/mcp", {}, AUTH, b"not json")[0] == 400
    assert handle("POST", "/mcp", {}, AUTH, b"[1]")[0] == 400
    assert handle("POST", "/mcp", {}, AUTH, b"x" * 70000)[0] == 413


def test_hosted_adapter(served):
    """The root api/index.py only adapts: a real HTTP round trip through it gives the same answer as handle()."""
    import importlib.util
    import threading
    import urllib.request
    from http.server import ThreadingHTTPServer
    spec = importlib.util.spec_from_file_location("hosted_index", Path(__file__).parents[2] / "api/index.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.handler.log_message = lambda *a, **k: None
    srv = ThreadingHTTPServer(("127.0.0.1", 0), mod.handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        base = f"http://127.0.0.1:{srv.server_address[1]}/api/index?__path="
        req = urllib.request.Request(base + "/v1/carbon-intensity&zone=France&start=2026-11-01T00:00Z&end=2026-11-01T03:00Z", headers=AUTH)
        with urllib.request.urlopen(req, timeout=10) as r:
            body = json.loads(r.read())
        assert body == get("/v1/carbon-intensity", zone="France", start="2026-11-01T00:00Z", end="2026-11-01T03:00Z")[1]
        with urllib.request.urlopen(base + "/v1/health", timeout=10) as r:
            assert json.loads(r.read()) == {"ok": True}
    finally:
        srv.shutdown()

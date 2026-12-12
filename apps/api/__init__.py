"""The live read API and MCP endpoint. Framework-free: `handle()` maps a request to (status, JSON body), and thin
adapters (the local server in `__main__`, the hosted function in `/api/index.py`) call it.

Serves what Carbon Sense owns, once, so other products read it here instead of keeping copies:
  GET  /v1/zones                                   zones, status, grade, windows held
  GET  /v1/carbon-intensity?zone=&start=&end=      carbon-intensity/v1 (results)
  GET  /v1/grid-data?zone=&start=&end=             grid-data/v1 (cleaned hourly generation, storage, flows)
  GET  /v1/gaps                                    the gap register of the latest window
  POST /mcp                                        the same four reads as MCP tools (JSON-RPC, stateless)
"""
from __future__ import annotations

import datetime as dt
import hmac
import json
import os
from functools import lru_cache
from pathlib import Path

API_VERSION = "v1"
MAX_HOURS = 24 * 62
DEFAULT_DIR = Path(__file__).resolve().parents[2] / "data" / "served"
MCP_PROTOCOL = "2025-03-26"


class ApiError(Exception):
    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status, self.message = status, message


# ---------- store: one folder per built window ----------

def data_dir() -> Path:
    return Path(os.environ.get("CARBON_SENSE_DATA", DEFAULT_DIR))


@lru_cache(maxsize=64)
def _load(path: str, mtime: float) -> dict:
    return json.loads(Path(path).read_text())


def _read(window: Path, name: str) -> dict:
    p = window / name
    return _load(str(p), p.stat().st_mtime)


def windows() -> list[Path]:
    """Window folders, oldest first. Where two windows overlap, the later-starting one wins."""
    d = data_dir()
    found = [p for p in d.iterdir() if (p / "carbon.json").exists()] if d.exists() else []
    if not found:
        raise ApiError(503, "no built window is available")
    return sorted(found, key=lambda p: _read(p, "carbon.json")["first_hour_unix"])


def _latest() -> Path:
    return windows()[-1]


# ---------- request parsing ----------

def _time(value: str | None, name: str) -> int | None:
    if value is None:
        return None
    try:
        if value.isdigit():
            return int(value)
        t = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
        return int((t if t.tzinfo else t.replace(tzinfo=dt.UTC)).timestamp())
    except ValueError:
        raise ApiError(400, f"{name} must be an ISO time (2026-11-03T00:00Z) or unix seconds") from None


def _range(q: dict) -> tuple[int | None, int | None]:
    start, end = _time(q.get("start"), "start"), _time(q.get("end"), "end")
    if start is not None and end is not None and end <= start:
        raise ApiError(400, "end must be after start")
    return start, end


def _zone(q: dict, known: list[str]) -> str:
    z = q.get("zone")
    if not z:
        raise ApiError(400, "zone is required; see /v1/zones")
    match = next((k for k in known if k.lower() == z.lower()), None)
    if not match:
        raise ApiError(404, f"unknown zone '{z[:60]}'; see /v1/zones")
    return match


def _slices(first_key: str, start, end):
    """Yield (window, first_hour, i0, i1, hour0) pieces that cover [start, end) without overlap, oldest first."""
    ws = windows()
    spans = []
    for w in ws:
        c = _read(w, "carbon.json")
        spans.append((w, c["first_hour_unix"], c["first_hour_unix"] + 3600 * c["meta"]["hours"]))
    lo = spans[0][1] if start is None and end is not None else None
    if start is None and end is None:                      # default: the last 24 hours held
        end = spans[-1][2]
        start = end - 24 * 3600
    start = lo if start is None else start
    end = spans[-1][2] if end is None else end
    if (end - start) > MAX_HOURS * 3600:
        raise ApiError(400, f"at most {MAX_HOURS} hours per request")
    pieces = []
    for n, (w, a, b) in enumerate(spans):
        b_eff = min(b, spans[n + 1][1]) if n + 1 < len(spans) else b      # a later window overrides the overlap
        s, e = max(start, a), min(end, b_eff)
        if e > s:
            i0, i1 = -(-(s - a) // 3600), -(-(e - a) // 3600)
            if i1 > i0:
                pieces.append((w, i0, i1, a + 3600 * i0))
    return pieces


# ---------- the four reads ----------

def zones() -> dict:
    ws = windows()
    latest = _read(ws[-1], "carbon.json")
    gaps = _read(ws[-1], "gaps.json")
    held = [{"start_unix": c["first_hour_unix"], "hours": c["meta"]["hours"], "state": c["meta"]["state"],
             "generated_at": c["meta"].get("generated_at")} for c in (_read(w, "carbon.json") for w in ws)]
    rows = [{"zone": r["zone"], "status": r["status"], "reason": r.get("reason"), "confidence_grade": r.get("confidence_grade"),
             "intensity_g_per_kwh": r.get("intensity_g_per_kwh"), "low": r.get("low"), "high": r.get("high")} for r in gaps["zones"]]
    return {"contract": "carbon-intensity/v1", "method_version": latest["meta"]["method_version"], "windows": held,
            "source": latest["meta"]["source"], "zones": sorted(rows, key=lambda r: r["zone"])}


def carbon_intensity(q: dict) -> dict:
    start, end = _range(q)
    latest = _read(_latest(), "carbon.json")
    all_zones = sorted({z for w in windows() for z in _read(w, "carbon.json")["hourly"]})
    zone = _zone(q, all_zones)
    keys = ("consumption", "low", "high", "production", "marginal_up")
    hours, series, states, stamps = [], {k: [] for k in keys}, set(), []
    for w, i0, i1, h0 in _slices("carbon.json", start, end):
        c = _read(w, "carbon.json")
        if zone not in c["hourly"]:
            continue
        hours += [h0 + 3600 * i for i in range(i1 - i0)]
        for k in keys:
            series[k] += c["hourly"][zone][k][i0:i1]
        states.add(c["meta"]["state"])
        stamps.append(c["meta"].get("generated_at"))
    grade = next((z["confidence_grade"] for z in latest["zones"] if z["zone"] == zone), None)
    return {"contract": "carbon-intensity/v1", "zone": zone, "unit": latest["meta"]["unit"],
            "method_version": latest["meta"]["method_version"], "state": sorted(states), "generated_at": stamps,
            "source": latest["meta"]["source"], "confidence_grade": grade,
            "note": "consumption/low/high = footprint; marginal_up = impact. Never add the two. Preliminary estimates.",
            "hour_start_unix": hours, **series}


def grid_data(q: dict) -> dict:
    start, end = _range(q)
    latest = _read(_latest(), "grid.json")
    all_zones = sorted({z for w in windows() if (w / "grid.json").exists() for z in _read(w, "grid.json")["zones"]})
    zone = _zone(q, all_zones)
    flat = ("unobserved_generation", "consumption", "storage_charge", "storage_discharge")
    hours, out = [], {"generation": {}, "net_import": {}, **{k: [] for k in flat}}
    pieces = [(w, i0, i1, h0) for (w, i0, i1, h0) in _slices("grid.json", start, end) if (w / "grid.json").exists()]
    total = sum(i1 - i0 for _, i0, i1, _ in pieces)
    done = 0
    for w, i0, i1, h0 in pieces:
        g = _read(w, "grid.json")["zones"].get(zone)
        n = i1 - i0
        hours += [h0 + 3600 * i for i in range(n)]
        for k in flat:
            out[k] += g[k][i0:i1] if g else [None] * n
        for group in ("generation", "net_import"):
            for name, values in (g[group] if g else {}).items():
                out[group].setdefault(name, [0] * done)
                out[group][name] += values[i0:i1]
            for values in out[group].values():           # a series absent in this window is zero there
                values += [0] * (done + n - len(values))
        done += n
    assert done == total
    return {"contract": "grid-data/v1", "zone": zone, "unit": latest["meta"]["unit"], "source": latest["meta"]["source"],
            "state": "preliminary", "not_modelled": latest["meta"]["not_modelled"], "hour_start_unix": hours, **out}


def gaps() -> dict:
    return _read(_latest(), "gaps.json")


# ---------- access ----------

def _tokens() -> list[str]:
    return [t for t in os.environ.get("CARBON_SENSE_API_TOKENS", "").split(",") if t.strip()]


def _authorised(headers: dict) -> bool:
    """Until the source's republication terms are confirmed, every read needs a token. No tokens set = closed."""
    given = (headers.get("authorization") or "").removeprefix("Bearer ").strip()
    return bool(given) and any(hmac.compare_digest(given, t.strip()) for t in _tokens())


# ---------- MCP (JSON-RPC over HTTP, stateless) ----------

_ZONE_ARGS = {"type": "object", "required": ["zone"], "properties": {
    "zone": {"type": "string", "description": "Zone name as listed by list_zones, e.g. Germany"},
    "start": {"type": "string", "description": "ISO time in UTC, e.g. 2026-11-03T00:00Z. Default: the last 24 hours held."},
    "end": {"type": "string", "description": "ISO time in UTC, exclusive"}}}
TOOLS = [
    {"name": "list_zones", "description": "Zones Carbon Sense models, with data-confidence grade, range and the time windows held.",
     "inputSchema": {"type": "object", "properties": {}}},
    {"name": "get_carbon_intensity", "description": "Hourly carbon of electricity in a zone, g CO2/kWh: footprint (consumption, with low/high range) "
     "and impact (marginal_up). Preliminary estimates; never add footprint and impact.", "inputSchema": _ZONE_ARGS},
    {"name": "get_grid_data", "description": "Cleaned hourly generation by fuel, consumption, storage and net imports by neighbour for a zone, in MW.",
     "inputSchema": _ZONE_ARGS},
    {"name": "get_gaps", "description": "The public gap register: what is not known, every assumed value with its basis, and how wide each zone's range is.",
     "inputSchema": {"type": "object", "properties": {}}},
]


def _call_tool(name: str, args: dict) -> dict:
    q = {k: str(v) for k, v in (args or {}).items() if v is not None}
    if name == "list_zones":
        return zones()
    if name == "get_carbon_intensity":
        return carbon_intensity(q)
    if name == "get_grid_data":
        return grid_data(q)
    if name == "get_gaps":
        return gaps()
    raise ApiError(404, f"unknown tool '{name[:60]}'")


def mcp(message: dict) -> dict | None:
    """One JSON-RPC message in, one out (None for a notification)."""
    mid, method = message.get("id"), message.get("method")
    ok = lambda result: {"jsonrpc": "2.0", "id": mid, "result": result}  # noqa: E731
    if method == "initialize":
        return ok({"protocolVersion": MCP_PROTOCOL, "capabilities": {"tools": {}},
                   "serverInfo": {"name": "carbon-sense", "version": API_VERSION}})
    if isinstance(method, str) and method.startswith("notifications/"):
        return None
    if method == "ping":
        return ok({})
    if method == "tools/list":
        return ok({"tools": TOOLS})
    if method == "tools/call":
        params = message.get("params") or {}
        try:
            body = _call_tool(params.get("name", ""), params.get("arguments") or {})
            return ok({"content": [{"type": "text", "text": json.dumps(body, separators=(",", ":"))}]})
        except ApiError as e:
            return ok({"content": [{"type": "text", "text": e.message}], "isError": True})
    return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": "method not found"}}


# ---------- router ----------

def handle(method: str, path: str, query: dict | None = None, headers: dict | None = None, body: bytes = b"") -> tuple[int, dict | None]:
    """Returns (HTTP status, JSON body or None). Never raises."""
    q = {k: v for k, v in (query or {}).items() if v not in (None, "")}
    h = {k.lower(): v for k, v in (headers or {}).items()}
    path = "/" + path.strip("/")
    try:
        if path == "/v1/health":
            return 200, {"ok": True}
        if path not in ("/v1/zones", "/v1/carbon-intensity", "/v1/grid-data", "/v1/gaps", "/mcp"):
            return 404, {"error": "not found; see /v1/zones"}
        if not _authorised(h):
            return 401, {"error": "a bearer token is required"}
        if path == "/mcp":
            if method != "POST":
                return 405, {"error": "POST a JSON-RPC message"}
            if len(body) > 65536:
                return 413, {"error": "request too large"}
            try:
                message = json.loads(body)
            except ValueError:
                return 400, {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "parse error"}}
            if not isinstance(message, dict):
                return 400, {"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "send one message, not a batch"}}
            reply = mcp(message)
            return (202, None) if reply is None else (200, reply)
        if method != "GET":
            return 405, {"error": "GET only"}
        if path == "/v1/zones":
            return 200, zones()
        if path == "/v1/carbon-intensity":
            return 200, carbon_intensity(q)
        if path == "/v1/grid-data":
            return 200, grid_data(q)
        return 200, gaps()
    except ApiError as e:
        return e.status, {"error": e.message}
    except Exception:                                        # noqa: BLE001  never leak internals
        return 500, {"error": "internal error"}

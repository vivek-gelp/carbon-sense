"""Energy-Charts (Fraunhofer ISE) source: hourly generation by type, load, storage and
cross-border physical flows per country. Raw files are stored untouched with URL and fetch time.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import time
import urllib.error
import urllib.request
from pathlib import Path

import numpy as np

from shared.method import GridState

API = "https://api.energy-charts.info"
COUNTRIES = {
    "de": "Germany", "fr": "France", "pl": "Poland", "nl": "Netherlands", "be": "Belgium", "at": "Austria",
    "ch": "Switzerland", "cz": "Czech Republic", "dk": "Denmark", "lu": "Luxembourg", "no": "Norway",
    "se": "Sweden", "it": "Italy", "es": "Spain", "pt": "Portugal", "sk": "Slovakia", "hu": "Hungary",
    "si": "Slovenia", "hr": "Croatia", "fi": "Finland", "ee": "Estonia", "lv": "Latvia", "lt": "Lithuania",
    "uk": "United Kingdom", "ie": "Ireland", "ro": "Romania", "bg": "Bulgaria", "gr": "Greece",
}
STORAGE_OUT = {"Hydro pumped storage", "Battery"}
STORAGE_IN = {"Hydro pumped storage consumption", "Battery Consumption"}
NOT_GENERATION = {"Load", "Residual load", "Renewable share of load", "Renewable share of generation",
                  "Cross border electricity trading"} | STORAGE_IN | STORAGE_OUT
KINDS = ("public_power", "cbpf")
RETRY_CODES = {429, 500, 502, 503, 504}   # rate limit and passing server errors: wait and try again


class IngestError(ValueError):
    """Raised when a raw file fails validation. The job stops; nothing is served from bad data."""


def url_for(kind: str, country: str, start: str, end: str) -> str:
    return f"{API}/{kind}?country={country}&start={start}&end={end}"


def fetch(raw_dir: str | Path, countries: list[str], start: str, end: str, pause: float = 1.0) -> list[Path]:
    """Download raw files that are missing. Never overwrites: raw data is kept untouched."""
    raw_dir = Path(raw_dir)
    raw_dir.mkdir(parents=True, exist_ok=True)
    written = []
    for c in countries:
        for kind in KINDS:
            path = raw_dir / f"{kind}_{c}.json"
            if path.exists() or path.with_suffix(".meta.json").exists():
                continue
            url = url_for(kind, c, start, end)
            body = None
            for wait in (20, 60, 120, None):                 # the source rate-limits and sometimes answers 503: back off, never hammer
                try:
                    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "carbon-sense"}), timeout=120) as r:
                        body = r.read()
                    break
                except urllib.error.HTTPError as e:
                    if e.code == 404:
                        break
                    if e.code not in RETRY_CODES or wait is None:
                        raise
                    time.sleep(wait)
                except (urllib.error.URLError, TimeoutError):  # dropped connection or timeout: same back-off
                    if wait is None:
                        raise
                    time.sleep(wait)
            if body is None:
                # The source has nothing for this country and window: record it; the zone becomes "not modelled".
                path.with_suffix(".meta.json").write_text(json.dumps(
                    {"url": url, "fetched_at": dt.datetime.now(dt.UTC).isoformat(timespec="seconds"), "status": 404}, indent=1))
                time.sleep(pause)
                continue
            path.write_bytes(body)
            meta = {"url": url, "fetched_at": dt.datetime.now(dt.UTC).isoformat(timespec="seconds"),
                    "sha256": hashlib.sha256(body).hexdigest(), "bytes": len(body)}
            path.with_suffix(".meta.json").write_text(json.dumps(meta, indent=1))
            written.append(path)
            time.sleep(pause)
    return written


def _hourly(ts, values, t0: int, n: int) -> np.ndarray:
    ts = np.asarray(ts, dtype=np.int64)
    v = np.array([np.nan if x is None else x for x in values], dtype=float)
    if ts.shape != v.shape:
        raise IngestError("timestamps and values differ in length")
    idx = (ts - t0) // 3600
    out = np.full(n, np.nan)
    ok = (idx >= 0) & (idx < n) & ~np.isnan(v)
    sums = np.bincount(idx[ok], weights=v[ok], minlength=n)
    counts = np.bincount(idx[ok], minlength=n)
    out[counts > 0] = sums[counts > 0] / counts[counts > 0]
    return out


def _read(path: Path, required: tuple[str, ...]) -> dict:
    try:
        d = json.loads(path.read_text())
    except (OSError, json.JSONDecodeError) as e:
        raise IngestError(f"{path.name}: unreadable ({e})") from e
    for key in required:
        if key not in d:
            raise IngestError(f"{path.name}: missing field '{key}'")
    if len(d["unix_seconds"]) < 2:
        raise IngestError(f"{path.name}: fewer than 2 time steps")
    return d


def _meta(path: Path) -> dict:
    return json.loads(path.read_text()) if path.exists() else {}


def parse(raw_dir: str | Path, countries: list[str], start: str, n_hours: int) -> GridState:
    """Read raw files into a GridState. start is ISO date-time in UTC, e.g. 2026-11-01T00:00Z."""
    raw_dir = Path(raw_dir)
    t0 = int(dt.datetime.fromisoformat(start.replace("Z", "+00:00")).timestamp())
    zones = [COUNTRIES[c] for c in countries]
    per_zone, fuels, flows, sources = [], [], {}, []
    for c in countries:
        metas = {k: _meta(raw_dir / f"{k}_{c}.meta.json") for k in KINDS}
        if any(m.get("status") == 404 and not (raw_dir / f"{k}_{c}.json").exists() for k, m in metas.items()):
            per_zone.append(({}, np.full(n_hours, np.nan), np.zeros(n_hours), np.zeros(n_hours)))   # source had no data
            sources += [{"file": f"{k}_{c}.json", **m} for k, m in metas.items()]
            continue
        pp = _read(raw_dir / f"public_power_{c}.json", ("unix_seconds", "production_types"))
        cb = _read(raw_dir / f"cbpf_{c}.json", ("unix_seconds", "countries"))
        gen, load = {}, np.full(n_hours, np.nan)
        charge, discharge = np.zeros(n_hours), np.zeros(n_hours)
        for p in pp["production_types"]:
            h = _hourly(pp["unix_seconds"], p["data"], t0, n_hours)
            name = p["name"]
            if name == "Load":
                load = h
            elif name in STORAGE_OUT:
                discharge += np.clip(np.nan_to_num(h), 0, None)
            elif name in STORAGE_IN:
                charge += np.clip(-np.nan_to_num(h), 0, None)
            elif name not in NOT_GENERATION:
                if np.nanmin(h, initial=0.0) < -0.05 * max(np.nanmax(h, initial=0.0), 1.0) - 50:
                    raise IngestError(f"public_power_{c}.json: '{name}' has large negative generation")
                gen[name] = h
                if name not in fuels:
                    fuels.append(name)
        if not gen:
            raise IngestError(f"public_power_{c}.json: no generation series")
        for x in cb["countries"]:
            if x["name"] != "sum":
                flows[(COUNTRIES[c], x["name"])] = _hourly(cb["unix_seconds"], x["data"], t0, n_hours) * 1000.0  # GW -> MW
        per_zone.append((gen, load, charge, discharge))
        for kind in KINDS:
            meta_path = raw_dir / f"{kind}_{c}.meta.json"
            meta = json.loads(meta_path.read_text()) if meta_path.exists() else {}
            sources.append({"file": f"{kind}_{c}.json", **meta})
    G = np.full((len(zones), len(fuels), n_hours), np.nan)
    for zi, (gen, *_rest) in enumerate(per_zone):
        for name, h in gen.items():
            G[zi, fuels.index(name)] = h
    return GridState(
        zones=zones, hours=t0 + 3600 * np.arange(n_hours), fuels=fuels, gen=G,
        load=np.array([p[1] for p in per_zone]), charge=np.array([p[2] for p in per_zone]),
        discharge=np.array([p[3] for p in per_zone]), flows=flows, sources=sources,
    )

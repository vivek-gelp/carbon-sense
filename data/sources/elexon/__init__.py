"""Great Britain from Elexon Insights (BMRS): half-hourly generation by fuel, pumped storage, interconnector
flows (dataset FUELHH) and demand (INDO). Returns a one-zone GridState named "United Kingdom", the name the
neighbouring zones' flow data uses. Northern Ireland is not covered and stays a boundary zone.

Transmission-level view: rooftop solar and small wind sit behind the meter and appear only as lower demand
(a published gap).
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

ZONE = "United Kingdom"
BASE = "https://data.elexon.co.uk/bmrs/api/v1"
CHUNK_DAYS = 7                                    # the API refuses longer ranges
FUEL_MAP = {                                      # Elexon fuel type -> the method's fuel group
    "CCGT": "Fossil gas", "OCGT": "Fossil gas", "COAL": "Fossil hard coal", "OIL": "Fossil oil", "NUCLEAR": "Nuclear",
    "BIOMASS": "Biomass", "NPSHYD": "Hydro Run-of-River", "WIND": "Wind offshore", "OTHER": "Others",
}
STORAGE = "PS"                                    # pumped storage: + generating, - pumping
INTERCONNECTORS = {                               # + = import into Great Britain
    "INTFR": "France", "INTIFA2": "France", "INTELEC": "France", "INTNED": "Netherlands", "INTNEM": "Belgium",
    "INTNSL": "Norway", "INTVKL": "Denmark", "INTEW": "Ireland", "INTGRNL": "Ireland", "INTIRL": "Northern Ireland",
}


class IngestError(ValueError):
    """Raw data failed validation; the run stops."""


def _day(t: dt.datetime) -> str:
    return t.strftime("%Y-%m-%d")


def chunks(start: str, end: str) -> list[tuple[str, str]]:
    """Inclusive settlement-date ranges of at most CHUNK_DAYS covering [start, end)."""
    a = dt.datetime.fromisoformat(start.replace("Z", "+00:00"))
    b = dt.datetime.fromisoformat(end.replace("Z", "+00:00"))
    a = a.replace(hour=0, minute=0) - dt.timedelta(days=1)       # settlement days are UK local; take a day of margin
    out = []
    while a < b + dt.timedelta(days=1):
        last = min(a + dt.timedelta(days=CHUNK_DAYS - 1), b + dt.timedelta(days=1))
        out.append((_day(a), _day(last)))
        a = last + dt.timedelta(days=1)
    return out


def url_for(kind: str, first: str, last: str) -> str:
    path = "datasets/FUELHH" if kind == "fuelhh" else "demand/outturn"
    return f"{BASE}/{path}?settlementDateFrom={first}&settlementDateTo={last}&format=json"


def fetch(raw_dir: str | Path, start: str, end: str, pause: float = 1.0) -> list[Path]:
    """Download raw files that are missing. Never overwrites."""
    raw_dir = Path(raw_dir)
    raw_dir.mkdir(parents=True, exist_ok=True)
    written = []
    for first, last in chunks(start, end):
        for kind in ("fuelhh", "demand"):
            path = raw_dir / f"elexon_{kind}_{first}.json"
            if path.exists():
                continue
            url = url_for(kind, first, last)
            body = None
            for wait in (20, 60, 120, None):
                try:
                    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "carbon-sense"}), timeout=120) as r:
                        body = r.read()
                    break
                except urllib.error.HTTPError as e:
                    if e.code != 429 or wait is None:
                        raise
                    time.sleep(wait)
            path.write_bytes(body)
            path.with_suffix(".meta.json").write_text(json.dumps(
                {"url": url, "fetched_at": dt.datetime.now(dt.UTC).isoformat(timespec="seconds"),
                 "sha256": hashlib.sha256(body).hexdigest(), "bytes": len(body)}, indent=1))
            written.append(path)
            time.sleep(pause)
    return written


def _rows(path: Path, fields: tuple[str, ...]) -> list[dict]:
    try:
        d = json.loads(path.read_text())
    except (OSError, json.JSONDecodeError) as e:
        raise IngestError(f"{path.name}: unreadable ({e})") from e
    rows = d.get("data") if isinstance(d, dict) else None
    if not isinstance(rows, list) or not rows:
        raise IngestError(f"{path.name}: no data rows")
    for f in fields:
        if f not in rows[0]:
            raise IngestError(f"{path.name}: missing field '{f}'")
    return rows


def _unix(s: str) -> int:
    return int(dt.datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp())


def parse(raw_dir: str | Path, start: str, n_hours: int) -> GridState:
    raw_dir = Path(raw_dir)
    t0 = _unix(start)
    files = sorted(raw_dir.glob("elexon_fuelhh_*.json")), sorted(raw_dir.glob("elexon_demand_*.json"))
    if not files[0] or not files[1]:
        raise IngestError("no Elexon raw files found")
    sums, counts, unknown = {}, {}, set()
    seen = set()
    for f in (p for p in files[0] if not p.name.endswith(".meta.json")):
        for r in _rows(f, ("startTime", "fuelType", "generation")):
            key = (r["startTime"], r["fuelType"])
            if key in seen or r["generation"] is None:               # chunks overlap by design; count each half hour once
                continue
            seen.add(key)
            i = (_unix(r["startTime"]) - t0) // 3600
            if 0 <= i < n_hours:
                ft = r["fuelType"]
                if ft not in FUEL_MAP and ft not in INTERCONNECTORS and ft != STORAGE:
                    unknown.add(ft)
                    continue
                sums.setdefault(ft, np.zeros(n_hours))[i] += r["generation"]
                counts.setdefault(ft, np.zeros(n_hours))[i] += 1
    if unknown:
        raise IngestError(f"unknown Elexon fuel types {sorted(unknown)}: map them before they are counted")
    if not any(ft in sums for ft in FUEL_MAP):
        raise IngestError("no generation rows inside the window")
    mean = {ft: np.where(counts[ft] > 0, sums[ft] / np.maximum(counts[ft], 1), np.nan) for ft in sums}
    for ft in FUEL_MAP:
        if ft in mean and np.nanmin(mean[ft]) < -50:
            raise IngestError(f"'{ft}' has large negative generation")
    fuels = list(dict.fromkeys(FUEL_MAP[ft] for ft in FUEL_MAP if ft in mean))
    gen = np.full((1, len(fuels), n_hours), np.nan)
    for ft, group in FUEL_MAP.items():
        if ft in mean:
            k = fuels.index(group)
            both = np.isnan(gen[0, k]) & np.isnan(mean[ft])
            gen[0, k] = np.where(both, np.nan, np.nan_to_num(gen[0, k]) + np.nan_to_num(mean[ft]))
    gen = np.clip(gen, 0, None)
    ps = np.nan_to_num(mean.get(STORAGE, np.zeros(n_hours)))
    flows = {}
    for ft, other in INTERCONNECTORS.items():
        if ft in mean:
            flows[(ZONE, other)] = flows.get((ZONE, other), np.zeros(n_hours)) + np.nan_to_num(mean[ft])
    dsum, dcount, dseen = np.zeros(n_hours), np.zeros(n_hours), set()
    for f in (p for p in files[1] if not p.name.endswith(".meta.json")):
        for r in _rows(f, ("startTime", "initialDemandOutturn")):
            if r["startTime"] in dseen or r["initialDemandOutturn"] is None:
                continue
            dseen.add(r["startTime"])
            i = (_unix(r["startTime"]) - t0) // 3600
            if 0 <= i < n_hours:
                dsum[i] += r["initialDemandOutturn"]
                dcount[i] += 1
    load = np.where(dcount > 0, dsum / np.maximum(dcount, 1), np.nan)
    sources = []
    for f in sorted(raw_dir.glob("elexon_*.json")):
        if not f.name.endswith(".meta.json"):
            meta = f.with_suffix(".meta.json")
            sources.append({"file": f.name, **(json.loads(meta.read_text()) if meta.exists() else {})})
    return GridState(zones=[ZONE], hours=t0 + 3600 * np.arange(n_hours), fuels=fuels, gen=gen, load=load[None, :],
                     charge=np.clip(-ps, 0, None)[None, :], discharge=np.clip(ps, 0, None)[None, :], flows=flows, sources=sources)

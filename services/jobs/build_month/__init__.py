"""Build one window end to end: raw -> balance -> emissions -> tracing (low/central/high) -> marginal ->
gap register -> served JSON + evidence-log entry.

python -m services.jobs.build_month --raw data/raw/2026-11 --start 2026-11-01T00:00Z --hours 720 --out out/2026-11 --with-elexon
Add --fetch to download missing raw files first.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
from pathlib import Path

import numpy as np

from data.registry import boundary_vector
from data.sources import elexon
from data.sources.energy_charts import COUNTRIES, fetch, parse
from features import evidence_log, gaps
from layers.balance import build
from layers.emissions import emissions, factors, unobserved_factor
from layers.marginal import marginal, pooled_audit
from layers.tracing import origin_shares, trace
from shared.method import METHOD_VERSION, content_hash, merge_states

SOURCE_EC = "Energy-Charts (Fraunhofer ISE), api.energy-charts.info: public_power and cbpf"
SOURCE_ELEXON = "Elexon Insights (BMRS), data.elexon.co.uk: FUELHH and demand outturn, for Great Britain"


def run(raw: str, start: str, hours: int, countries: list[str] | None = None, with_elexon: bool = False) -> dict:
    countries = countries or list(COUNTRIES)
    state = parse(raw, countries, start, hours)
    source = SOURCE_EC
    if with_elexon:                                          # Great Britain from its own operator's data
        state = merge_states(state, elexon.parse(raw, start, hours))
        source = f"{SOURCE_EC}; {SOURCE_ELEXON}"
    bal = build(state)
    if not bal.zones:
        raise SystemExit("no zone has enough data to model")
    bvec = np.array(boundary_vector(bal.boundary))
    traces, E_central, fu_central = {}, None, None
    for name, (scale, mode, bscale) in gaps.band_runs().items():
        E = emissions(bal, "direct", scale)
        fu = unobserved_factor(bal, E, mode)
        traces[name] = trace(bal, E, fu, bvec * bscale, with_origin=(name == "central"))
        if name == "central":
            E_central, fu_central = E, fu
    E_life = emissions(bal, "lifecycle")
    life = trace(bal, E_life, unobserved_factor(bal, E_life, "neutral"), bvec)
    marg = marginal(bal, traces["central"], factors(bal.fuels), fu_central, bvec)
    audit = pooled_audit(bal, E_central)
    register = gaps.register(bal, traces["low"], traces["central"], traces["high"], marg)
    origin = origin_shares(bal, traces["central"])
    w = bal.consumption
    wmean = lambda x, i: float((x[i] * w[i]).sum() / w[i].sum())  # noqa: E731
    c = traces["central"]
    zones, hourly = [], {}
    grade = {r["zone"]: r["confidence_grade"] for r in register["zones"]}
    for i, z in enumerate(bal.zones):
        G = bal.total_gen[i]
        dis = bal.discharge[i]
        zones.append({
            "zone": z, "confidence_grade": grade[z],
            "production_g_per_kwh": round(float(E_central[i].sum() / max(G.sum(), 1e-9))),
            "consumption_g_per_kwh": round(wmean(c.intensity, i)),
            "low": round(wmean(traces["low"].intensity, i)), "high": round(wmean(traces["high"].intensity, i)),
            "lifecycle_g_per_kwh": round(wmean(life.intensity, i)),
            "hour_min": round(float(c.intensity[i].min())), "hour_max": round(float(c.intensity[i].max())),
            "marginal_up_g_per_kwh": round(wmean(marg.up, i)), "marginal_down_g_per_kwh": round(wmean(marg.down, i)),
            "marginal_same_hour_g_per_kwh": round(wmean(marg.up_immediate, i)),
            "storage_discharge_g_per_kwh": round(float((c.discharge_intensity[i] * dis).sum() / dis.sum())) if dis.sum() > 0 else None,
            "unobserved_share": bal.stats[z]["unobserved_share"], "import_share": bal.stats[z]["import_share"],
            "origin": origin[z],
        })
        hourly[z] = {
            "consumption": np.round(c.intensity[i]).astype(int).tolist(),
            "low": np.round(traces["low"].intensity[i]).astype(int).tolist(),
            "high": np.round(traces["high"].intensity[i]).astype(int).tolist(),
            "production": np.round(E_central[i] / np.maximum(G, 1e-9)).astype(int).tolist(),
            "marginal_up": np.round(marg.up[i]).astype(int).tolist(),
        }
    tot = w.sum()
    system = {
        "zones": len(bal.zones), "consumption_twh": round(float(tot) / 1e6, 2),
        "emissions_kt": round(float(E_central.sum()) / 1e6, 1),
        "average_g_per_kwh": round(float(E_central.sum() / bal.total_gen.sum())),
        "marginal_up_g_per_kwh": round(float((marg.up * w).sum() / tot)),
        "marginal_same_hour_g_per_kwh": round(float((marg.up_immediate * w).sum() / tot)),
        "conservation_residual": c.max_residual,
        "carbon_in_kt": round(c.carbon_in_kg / 1e6, 3), "carbon_assigned_kt": round(c.carbon_assigned_kg / 1e6, 3),
        "storage_stock_change_kt": round(c.stock_change_kg / 1e6, 3),
    }
    result = {
        "meta": {"method_version": METHOD_VERSION, "window_start": start, "hours": hours, "state": "preliminary",
                 "source": source,
                 "raw_files": state.sources, "unit": "g CO2 per kWh, direct, at grid level (network losses included in consumption)"},
        "system": system, "audit": audit, "zones": zones, "hourly": hourly, "first_hour_unix": int(bal.hours[0]),
    }
    return {"result": result, "gaps": register, "grid": _grid(bal, state.sources, start, hours, source)}


def _grid(bal, sources, start: str, hours: int, source: str) -> dict:
    """The cleaned hourly energy data this product owns and serves (grid-data/v1). MW, hourly means, UTC."""
    ints = lambda x: np.round(x).astype(int).tolist()  # noqa: E731
    names = bal.zones + bal.boundary
    zones = {}
    for i, z in enumerate(bal.zones):
        net = np.concatenate([bal.imports[i] - bal.imports[:, i], bal.ext_imports[i] - bal.ext_exports_by[i]])
        zones[z] = {
            "generation": {k: ints(bal.gen[i, j]) for j, k in enumerate(bal.fuels) if bal.gen[i, j].any()},
            "unobserved_generation": ints(bal.unobserved[i]),
            "consumption": ints(bal.consumption[i]),
            "storage_charge": ints(bal.charge[i]), "storage_discharge": ints(bal.discharge[i]),
            "net_import": {names[m]: ints(net[m]) for m in range(len(names)) if np.abs(net[m]).max() >= 0.5},
        }
    return {"meta": {"contract": "grid-data/v1", "window_start": start, "hours": hours, "state": "preliminary",
                     "unit": "MW, hourly mean, UTC; net_import positive = into the zone",
                     "source": source,
                     "raw_files": sources, "not_modelled": {b: bal.stats[b]["reason"] for b in bal.boundary if b in bal.stats}},
            "first_hour_unix": int(bal.hours[0]), "zones": zones}


def write(out_dir: str, built: dict, web_dir: str | None, now: str, served_dir: str | None = None) -> dict:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    digest = content_hash({"result": built["result"], "gaps": built["gaps"]})   # grid data is input, not result
    built["result"]["meta"]["generated_at"] = now
    built["result"]["meta"]["payload_sha256"] = digest
    for target in [out] + ([Path(web_dir)] if web_dir else []):
        target.mkdir(parents=True, exist_ok=True)
        (target / "carbon.json").write_text(json.dumps(built["result"], separators=(",", ":")))
        (target / "gaps.json").write_text(json.dumps(built["gaps"], indent=1))
    built["grid"]["meta"]["generated_at"] = now
    for target in [out] + ([Path(served_dir)] if served_dir else []):
        target.mkdir(parents=True, exist_ok=True)
        (target / "grid.json").write_text(json.dumps(built["grid"], separators=(",", ":")))
        if served_dir and target != out:
            (target / "carbon.json").write_text(json.dumps(built["result"], separators=(",", ":")))
            (target / "gaps.json").write_text(json.dumps(built["gaps"], indent=1))
    log = (Path(web_dir) if web_dir else out) / "evidence_log.jsonl"
    entry = evidence_log.append(log, "window-build", digest, now, "preliminary",
                                f"{built['result']['meta']['window_start']} +{built['result']['meta']['hours']}h, {METHOD_VERSION}")
    return entry


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--raw", required=True)
    ap.add_argument("--start", required=True)
    ap.add_argument("--hours", type=int, required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--web", default=None, help="also write served files here (e.g. apps/web/data)")
    ap.add_argument("--served", default=None, help="also write the API's window folder here (e.g. data/served/2026-11)")
    ap.add_argument("--countries", default=None, help="comma-separated country codes; default all")
    ap.add_argument("--fetch", action="store_true")
    ap.add_argument("--with-elexon", action="store_true", help="model Great Britain from Elexon data (zone 'United Kingdom')")
    ap.add_argument("--now", default=None)
    a = ap.parse_args(argv)
    countries = a.countries.split(",") if a.countries else list(COUNTRIES)
    if a.fetch:
        end = (dt.datetime.fromisoformat(a.start.replace("Z", "+00:00")) + dt.timedelta(hours=a.hours)).strftime("%Y-%m-%dT%H:%MZ")
        fetch(a.raw, countries, a.start, end)
        if a.with_elexon:
            elexon.fetch(a.raw, a.start, end)
    built = run(a.raw, a.start, a.hours, countries, a.with_elexon)
    now = a.now or dt.datetime.now(dt.UTC).isoformat(timespec="seconds")
    entry = write(a.out, built, a.web, now, a.served)
    s = built["result"]["system"]
    print(f"{s['zones']} zones, average {s['average_g_per_kwh']} g/kWh, marginal {s['marginal_up_g_per_kwh']} g/kWh, "
          f"conservation residual {s['conservation_residual']:.1e}; log entry {entry['seq']} {entry['hash'][:12]}")



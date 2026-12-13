"""Turn a customer's hourly (or 15-minute) meter file into a buyer report or an impact statement, using a built window.

python -m services.jobs.statement buyer  --window out/2026-11 --zone Germany --meter meter.csv [--contract plant.csv] [--out report.json]
python -m services.jobs.statement impact --window out/2026-11 --zone Germany --generation plant.csv [--out statement.json]
python -m services.jobs.statement impact --window out/2026-11 --zone Germany --charge ch.csv --discharge dis.csv

CSV: a header line, then `timestamp,kwh`. Timestamps are ISO in UTC (2026-11-03T14:00Z) and mark the start of the
interval; finer steps are summed to the hour. Customer files never go in the repo.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
from pathlib import Path

import numpy as np

from features import footprint, impact
from shared.method import METHOD_VERSION


class MeterFileError(ValueError):
    """The meter file cannot be used; nothing is computed."""


def read_hourly_csv(path: str | Path, first_hour_unix: int, n_hours: int) -> np.ndarray:
    """kWh per hour of the window; NaN where the file has no reading."""
    sums, seen = np.zeros(n_hours), np.zeros(n_hours, dtype=bool)
    inside = total = 0
    with open(path, newline="") as f:
        rows = csv.reader(f)
        header = next(rows, None)
        if not header or len(header) < 2:
            raise MeterFileError("expected a header and two columns: timestamp,kwh")
        for n, row in enumerate(rows, start=2):
            if not row or not "".join(row).strip():
                continue
            try:
                t = dt.datetime.fromisoformat(row[0].strip().replace("Z", "+00:00"))
                v = float(row[1])
            except (ValueError, IndexError):
                raise MeterFileError(f"line {n}: cannot read '{','.join(row)[:60]}'") from None
            if t.tzinfo is None:
                t = t.replace(tzinfo=dt.UTC)
            total += 1
            i = (int(t.timestamp()) - first_hour_unix) // 3600
            if 0 <= i < n_hours:
                sums[i] += v
                seen[i] = True
                inside += 1
    if not total:
        raise MeterFileError("the file has no data rows")
    if not inside:
        raise MeterFileError("no reading falls inside the built window")
    return np.where(seen, sums, np.nan)


def _window(window: str | Path, zone: str) -> dict:
    w = Path(window)
    c = json.loads((w / "carbon.json").read_text())
    if zone not in c["hourly"]:
        raise MeterFileError(f"zone '{zone}' is not modelled in this window")
    g = json.loads((w / "grid.json").read_text())
    h = c["hourly"][zone]
    return {"meta": c["meta"], "first": c["first_hour_unix"], "n": c["meta"]["hours"],
            "grade": next(z["confidence_grade"] for z in c["zones"] if z["zone"] == zone),
            **{k: np.array(h[k], dtype=float) for k in ("consumption", "low", "high", "marginal_up")},
            "zone_mw": np.array(g["zones"][zone]["consumption"], dtype=float)}


def _provenance(w: dict, zone: str) -> dict:
    m = w["meta"]
    return {"zone": zone, "window_start": m["window_start"], "hours": m["hours"], "state": m["state"], "method_version": METHOD_VERSION,
            "source": m["source"], "grid_result_sha256": m.get("payload_sha256"), "data_confidence_grade": w["grade"],
            "note": "Preliminary estimate. Footprint and impact are separate ledgers and are never added or netted."}


def buyer(window: str, zone: str, meter: str, contract: str | None = None, certificates_kwh: float = 0.0, loss_share: float = 0.0) -> dict:
    if not footprint.ENABLED:
        raise SystemExit("footprint feature is switched off")
    w = _window(window, zone)
    q = read_hourly_csv(meter, w["first"], w["n"])
    gen = read_hourly_csv(contract, w["first"], w["n"]) if contract else None
    return {"kind": "buyer footprint report", **_provenance(w, zone),
            "report": footprint.buyer_report(q, w["consumption"], w["low"], w["high"], gen, certificates_kwh, loss_share)}


def impact_statement(window: str, zone: str, generation: str | None = None, charge: str | None = None, discharge: str | None = None) -> dict:
    if not impact.ENABLED:
        raise SystemExit("impact feature is switched off")
    w = _window(window, zone)
    read = lambda p: read_hourly_csv(p, w["first"], w["n"]) if p else None  # noqa: E731
    return {**_provenance(w, zone),
            "statement": impact.impact_statement(w["marginal_up"], w["zone_mw"], w["consumption"], read(generation), read(charge), read(discharge))}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("buyer", "impact"):
        p = sub.add_parser(name)
        p.add_argument("--window", required=True, help="folder with carbon.json and grid.json from build_month")
        p.add_argument("--zone", required=True)
        p.add_argument("--out", default=None)
    b, i = sub.choices["buyer"], sub.choices["impact"]
    b.add_argument("--meter", required=True)
    b.add_argument("--contract", default=None, help="hourly generation of a contracted plant, for hourly matching")
    b.add_argument("--certificates-kwh", type=float, default=0.0)
    b.add_argument("--loss-share", type=float, default=0.0)
    i.add_argument("--generation", default=None)
    i.add_argument("--charge", default=None)
    i.add_argument("--discharge", default=None)
    a = ap.parse_args(argv)
    try:
        result = buyer(a.window, a.zone, a.meter, a.contract, a.certificates_kwh, a.loss_share) if a.cmd == "buyer" else \
            impact_statement(a.window, a.zone, a.generation, a.charge, a.discharge)
    except (MeterFileError, ValueError) as e:
        raise SystemExit(f"stopped: {e}") from None
    text = json.dumps(result, indent=1)
    if a.out:
        Path(a.out).write_text(text)
    print(text)
    return result

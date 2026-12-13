"""One smoke test for the one screen. Needs node with playwright; skipped where that is missing."""
import functools
import http.server
import json
import os
import shutil
import subprocess
import threading
from pathlib import Path

import pytest

from services.jobs.build_month import main

WEB = Path(__file__).parent
SAMPLES = WEB.parents[1] / "data/sources/energy_charts/samples"


def _playwright_available():
    if not shutil.which("node"):
        return False
    return subprocess.run(["node", "-e", "require('playwright')"], capture_output=True).returncode == 0


def test_page_references_only_files_that_exist():
    html = (WEB / "index.html").read_text()
    for name in ("tokens.css", "style.css", "app.js"):
        assert name in html and (WEB / name).exists()
    js = (WEB / "app.js").read_text()
    assert "data/carbon.json" in js and "data/gaps.json" in js
    import re
    fetched = re.findall(r"fetch\('([^']+)'", js)
    assert fetched and all(u.startswith("data/") for u in fetched)          # the page calls nothing but its own data files


@pytest.mark.skipif(not _playwright_available(), reason="node with playwright not installed")
def test_screen_loads_and_shows_results_and_gaps(tmp_path):
    site = tmp_path / "site"
    site.mkdir()
    for name in ("index.html", "tokens.css", "style.css", "app.js"):
        shutil.copy(WEB / name, site / name)
    shutil.copytree(WEB / "fonts", site / "fonts")
    main(["--raw", str(SAMPLES), "--start", "2026-11-01T00:00Z", "--hours", "48", "--countries", "de,fr,ch,at",
          "--now", "2026-12-11T00:00:00Z", "--out", str(tmp_path / "out"), "--web", str(site / "data")])
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(site))
    handler.log_message = lambda *a, **k: None
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        meter = WEB.parents[1] / "services/jobs/statement/samples/synthetic_factory_meter_15min.csv"
        r = subprocess.run(["node", str(WEB / "smoke.cjs"), f"http://127.0.0.1:{srv.server_address[1]}/"],
                           capture_output=True, text=True, timeout=120, env={**os.environ, "METER_FILE": str(meter)})
    finally:
        srv.shutdown()
    assert r.returncode == 0, r.stderr
    out = json.loads(r.stdout.strip().splitlines()[-1])
    assert out["errors"] == []
    assert out["zones"] == 4 and out["gapZones"] >= 4
    assert out["knownGaps"] >= 5 and out["assumptions"] >= 10
    assert out["chartLines"] >= 2 and out["tiles"] >= 3
    assert "Energy-Charts" in out["source"]
    assert out["ownExample"][0].endswith("kWh") and len(out["ownExample"]) == 4
    assert out["ownFile"][0] == "4,560 kWh"                              # the same total the Python job reports for this file
    kg = float(out["ownFile"][1].replace(" kg", "").replace(",", ""))
    from services.jobs.statement import buyer
    expected = buyer(str(tmp_path / "out"), "Germany", str(meter))["report"]["hourly_location_kg"]
    assert abs(kg - expected) <= 1                                       # browser and Python agree
    assert "Line 2" in out["ownError"]

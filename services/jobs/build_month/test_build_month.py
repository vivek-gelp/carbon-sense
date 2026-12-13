import json
from pathlib import Path

from features.evidence_log import verify
from services.jobs.build_month import main, run

SAMPLES = Path(__file__).parents[3] / "data/sources/energy_charts/samples"
ARGS = ["--raw", str(SAMPLES), "--start", "2026-11-01T00:00Z", "--hours", "48", "--countries", "de,fr,ch,at",
        "--now", "2026-12-11T00:00:00Z"]


def test_job_writes_results_gaps_and_log(tmp_path):
    main(ARGS + ["--out", str(tmp_path / "out"), "--web", str(tmp_path / "web")])
    res = json.loads((tmp_path / "web/carbon.json").read_text())
    gaps = json.loads((tmp_path / "web/gaps.json").read_text())
    assert res["meta"]["state"] == "preliminary" and res["meta"]["method_version"].startswith("carbon-method/")
    assert res["meta"]["raw_files"] and res["meta"]["source"]
    assert res["system"]["conservation_residual"] < 1e-9
    assert [z["zone"] for z in res["zones"]] == ["Germany", "France", "Switzerland", "Austria"]
    assert len(res["hourly"]["Germany"]["consumption"]) == 48
    assert gaps["summary"]["zones_modelled"] == 4 and gaps["known_gaps"]
    ok, root = verify(tmp_path / "web/evidence_log.jsonl")
    assert ok and len(root) == 64
    assert (tmp_path / "out/carbon.json").exists()


def test_same_inputs_give_the_same_fingerprint(tmp_path):
    from shared.method import content_hash
    a = run(str(SAMPLES), "2026-11-01T00:00Z", 48, ["de", "fr", "ch", "at"])
    b = run(str(SAMPLES), "2026-11-01T00:00Z", 48, ["de", "fr", "ch", "at"])
    assert content_hash(a) == content_hash(b)


def test_great_britain_joins_the_model_from_elexon(tmp_path):
    import shutil
    raw = tmp_path / "raw"
    raw.mkdir()
    for folder in (SAMPLES, SAMPLES.parents[1] / "elexon/samples"):
        for f in folder.glob("*.json"):
            shutil.copy(f, raw / f.name)
    built = run(str(raw), "2026-11-01T00:00Z", 48, ["de", "fr", "ch", "at"], with_elexon=True)
    zones = {z["zone"]: z for z in built["result"]["zones"]}
    assert "United Kingdom" in zones and 50 < zones["United Kingdom"]["consumption_g_per_kwh"] < 400
    assert "United Kingdom" in zones["France"]["origin"] or zones["France"]["import_share"] >= 0
    assert built["result"]["system"]["conservation_residual"] < 1e-9
    assert "Elexon" in built["result"]["meta"]["source"]
    assert "Northern Ireland" in built["gaps"]["summary"]["boundary_zones"]

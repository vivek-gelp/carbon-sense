import json

from services.research.three_month_check import read, table


def window(tmp_path, name, avg):
    d = tmp_path / name
    d.mkdir()
    (d / "carbon.json").write_text(json.dumps({
        "meta": {"window_start": f"{name}-01T00:00Z", "method_version": "m"},
        "system": {"zones": 1, "average_g_per_kwh": avg, "marginal_up_g_per_kwh": 300.0, "marginal_same_hour_g_per_kwh": 200.0, "conservation_residual": 1e-16},
        "audit": [{"horizon_hours": 24, "avoided_g_per_kwh_vre": 310.0, "avoided_g_per_kwh_vre_se": 20.0}],
        "zones": [{"zone": "Germany", "confidence_grade": "C", "consumption_g_per_kwh": avg + 100, "low": avg, "high": avg + 200, "marginal_up_g_per_kwh": 400.0}],
    }))
    return d


def test_reads_a_window_and_tabulates_two(tmp_path):
    a, b = window(tmp_path, "2026-09", 180.0), window(tmp_path, "2026-10", 200.0)
    r = read(a)
    assert r["window"] == "2026-09" and r["consumed"] == {"Germany": 280.0} and r["grades"] == {"C": 1}
    t = table([a, b])
    assert "| | 2026-09 | 2026-10 |" in t and "| Average, g/kWh | 180 | 200 |" in t and "310 ± 20" in t
    assert "| France consumed (range) | n/a | n/a |" in t

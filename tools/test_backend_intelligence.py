"""tools/test_backend_intelligence.py — End-to-End Verification for Backend Visual Intelligence & Avatar Mode."""
from __future__ import annotations

import json
import socket
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import uvicorn
from playwright.sync_api import sync_playwright
from starlette.testclient import TestClient

from core.backend_intelligence import (
    export_diagnostics,
    get_architecture_graph,
    get_system_snapshot,
    inspect_databases,
    list_traces,
    record_trace,
)
from dashboard.server import DashboardServer


def test_observability_endpoints():
    srv = DashboardServer()
    client = TestClient(srv._build_app())

    endpoints = [
        "/api/observability/architecture",
        "/api/observability/traces",
        "/api/observability/databases",
        "/api/observability/routes",
        "/api/observability/system",
        "/api/observability/export",
    ]
    for ep in endpoints:
        r_unauth = client.get(ep)
        assert r_unauth.status_code == 401, f"Expected 401 on {ep}, got {r_unauth.status_code}"
        assert r_unauth.headers.get("X-Trace-Id"), f"Missing X-Trace-Id on {ep}"

    tok = "obs-e2e-tok"
    srv._tokens[tok] = time.time()
    hdrs = {"Authorization": f"Bearer {tok}"}

    r_arch = client.get("/api/observability/architecture", headers=hdrs)
    assert r_arch.status_code == 200
    assert r_arch.headers.get("X-Trace-Id")
    arch = r_arch.json()
    assert "nodes" in arch and len(arch["nodes"]) >= 1

    r_traces = client.get("/api/observability/traces?limit=20", headers=hdrs)
    assert r_traces.status_code == 200
    assert isinstance(r_traces.json().get("traces"), list)

    r_dbs = client.get("/api/observability/databases", headers=hdrs)
    assert r_dbs.status_code == 200
    assert isinstance(r_dbs.json().get("databases"), list)

    r_routes = client.get("/api/observability/routes", headers=hdrs)
    assert r_routes.status_code == 200
    assert len(r_routes.json().get("routes", [])) >= 6

    r_sys = client.get("/api/observability/system", headers=hdrs)
    assert r_sys.status_code == 200
    assert "cpu" in r_sys.json() or "memory" in r_sys.json() or len(r_sys.json()) > 0

    r_exp = client.get("/api/observability/export", headers=hdrs)
    assert r_exp.status_code == 200
    exp_text = json.dumps(r_exp.json())
    assert tok not in exp_text, "Bearer token leaked into diagnostic export!"

    r_gr_def = client.get("/api/greeting/context", headers=hdrs)
    assert r_gr_def.status_code == 200
    assert "Assalamu Alaikum, Tarik!" in r_gr_def.json()["reply"]
    assert r_gr_def.json()["gesture"] == "salaam_hand_heart"

    r_gr_salam = client.get("/api/greeting/context?text=Assalamu%20Alaikum", headers=hdrs)
    assert r_gr_salam.status_code == 200
    assert "Wa Alaikum Assalam" in r_gr_salam.json()["reply"]

    r_gr_nam = client.get("/api/greeting/context?text=Namaste", headers=hdrs)
    assert r_gr_nam.status_code == 200
    assert "Namaste" in r_gr_nam.json()["reply"]
    assert r_gr_nam.json()["gesture"] == "namaste_anjali"

    r_orin = client.get("/api/orin/runtime", headers=hdrs)
    assert r_orin.status_code == 200
    assert r_orin.json()["recommended_mode"] in ("eco", "balanced", "performance")

    r_obs = client.post("/api/obsidian/sync", json={"title": "Test Note", "content": "# AYAT\nVerified"}, headers=hdrs)
    assert r_obs.status_code == 200 and r_obs.json()["ok"]

    import zipfile
    kit_zip = ROOT / "docs" / "AYAT_ANTIGRAVITY_ADAPTATION_KIT.zip"
    assert kit_zip.exists()
    with zipfile.ZipFile(kit_zip) as zf:
        assert ".agents/skills/ayat-project-adapter/SKILL.md" in zf.namelist()


def test_backend_intelligence_units():
    t = record_trace("GET", "/api/test/unit", 200, 12.5, trace_id="trace-unit-001")
    assert t["trace_id"] == "trace-unit-001"
    traces = list_traces(limit=10)
    assert any(x.get("trace_id") == "trace-unit-001" for x in traces)
    dbs = inspect_databases()
    assert dbs.get("ok") and isinstance(dbs.get("databases"), list)
    assert isinstance(get_system_snapshot(), dict)
    assert "nodes" in get_architecture_graph()
    diag = export_diagnostics()
    assert isinstance(diag, dict)


def test_playwright_backend_intel_and_avatar():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = int(s.getsockname()[1])

    srv = DashboardServer()
    tok = "e2e-obs-tok"
    srv._tokens[tok] = time.time()
    server = uvicorn.Server(uvicorn.Config(srv._build_app(), host="127.0.0.1", port=port, log_level="warning"))
    threading.Thread(target=server.run, daemon=True).start()
    time.sleep(1.2)

    errors: list[str] = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1280, "height": 800})
        page.on("pageerror", lambda exc: errors.append(f"PAGEERROR: {exc}"))
        page.on("console", lambda msg: errors.append(f"CONSOLE_ERR: {msg.text}") if msg.type == "error" else None)

        page.goto(f"http://127.0.0.1:{port}/os/", wait_until="networkidle")
        page.evaluate(f"sessionStorage.setItem('jarvis_token', '{tok}')")
        page.reload(wait_until="networkidle")

        # Verify 3D Avatar Hijab / Outfit / Salaam-Namaste gesture controls (switch from Particle Orb default)
        page.get_by_role("button", name="3D Avatar", exact=True).click()
        page.get_by_role("button", name="Hijab: On", exact=True).click()
        page.get_by_role("button", name="Hijab: Off", exact=True).wait_for(state="visible", timeout=2000)
        page.get_by_role("button", name="Gesture: salaam", exact=True).click()
        page.get_by_role("button", name="Gesture: namaste", exact=True).wait_for(state="visible", timeout=2000)

        # Open Live Monitor & Backend Intel window and cycle tabs
        page.get_by_role("button", name="Live Monitor", exact=True).click()
        page.get_by_text("Live Monitor & Backend Intel", exact=True).wait_for(state="visible", timeout=3000)
        for tab in ("Request Traces", "Database Explorer", "API Explorer", "System Resources"):
            page.get_by_role("button", name=tab, exact=True).click()
            page.wait_for_timeout(200)

        browser.close()

    server.should_exit = True
    assert not errors, f"Browser errors: {errors}"


if __name__ == "__main__":
    test_backend_intelligence_units()
    print("PASS  test_backend_intelligence_units")
    test_observability_endpoints()
    print("PASS  test_observability_endpoints")
    test_playwright_backend_intel_and_avatar()
    print("PASS  test_playwright_backend_intel_and_avatar (0 console/page errors)")
    print("\nALL BACKEND INTELLIGENCE TESTS PASSED")

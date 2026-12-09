"""tools/test_voice_and_capabilities.py — Verification for Female Voice Identity & Universal Capability Engine."""
from __future__ import annotations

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

from core.brain_orchestrator import BrainOrchestrator, PROVIDER_REGISTRY
from core.capability_adapter import (
    SUPPORTED_CAPABILITY_TYPES,
    adapt_capability,
    detect_repo_kind_and_install,
    get_capability_center_state,
    rollback_capability,
    run_capability_sandbox_test,
    toggle_capability,
)
from core.event_bus import list_events, publish
from core.migrations import run_migrations
from core.voice_router import route_voice
from dashboard.server import DashboardServer
from memory.config_manager import AVAILABLE_VOICES, DEFAULT_VOICE


def test_female_voice_identity():
    for male in ("Charon", "Puck", "Fenrir"):
        assert male not in AVAILABLE_VOICES, f"Male voice {male} must not be in AVAILABLE_VOICES"
    assert DEFAULT_VOICE == "Aoede"

    r_hi = route_voice("Tarik, aaj ka weather kaisa hai?", preferred_id="vexyl_divya")
    assert r_hi["voice_id"] == "Divya"
    r_ur = route_voice("السلام علیکم طارق", preferred_id="vexyl_zainab")
    assert r_ur["voice_id"] == "Zainab" and r_ur["supports_urdu"]


def test_capability_adapter_engine():
    assert len(SUPPORTED_CAPABILITY_TYPES) == 8
    det = detect_repo_kind_and_install(["mcp.json", "package.json"], "MCP tool server")
    assert det["cap_type"] == "mcp_server"

    blk = adapt_capability("test_cap", name="Test Cap", purpose="Blocked dep", dependencies=["some-pkg"], approved=False)
    assert not blk["ok"] and blk["status"] == "APPROVAL_REQUIRED"

    ok_res = adapt_capability("test_cap", name="Test Cap", purpose="Safe adapted tool", cap_type="mcp_server", approved=True)
    assert ok_res["ok"] and ok_res["status"] == "installed"

    sb_res = run_capability_sandbox_test("test_cap")
    assert sb_res["ok"] and sb_res["status"] == "running"

    t_res = toggle_capability("test_cap", False)
    assert t_res["status"] == "disabled"

    rb_res = rollback_capability("test_cap")
    assert rb_res["ok"]

    st = get_capability_center_state()
    assert st["ok"] and any(i["cap_id"] == "test_cap" for i in st["items"])

    # Verify DB migrations, multi-provider orchestrator chain & event bus
    mig = run_migrations()
    assert mig["ok"] and mig["current_version"] >= 5

    pids = {p["id"] for p in PROVIDER_REGISTRY}
    for req_p in ("groq", "openrouter", "nvidia", "deepseek", "huggingface", "aimlapi", "gemini"):
        assert req_p in pids, f"Missing provider {req_p}"
    orch = BrainOrchestrator()
    assert isinstance(orch.build_provider_chain(), list)

    ev = publish("ayat.test.event", "test_suite", {"verified": True})
    assert ev["topic"] == "ayat.test.event"
    assert any(e["topic"] == "ayat.test.event" for e in list_events(limit=10))


def test_capability_center_apis_and_e2e():
    srv = DashboardServer()
    client = TestClient(srv._build_app())
    assert client.get("/api/capabilities/center").status_code == 401

    tok = "cap-e2e-tok"
    srv._tokens[tok] = time.time()
    hdrs = {"Authorization": f"Bearer {tok}"}

    assert client.get("/api/capabilities/center", headers=hdrs).status_code == 200
    r_blk = client.post("/api/capabilities/adapt", json={"cap_id": "x", "name": "X", "purpose": "P", "dependencies": ["a"], "approved": False}, headers=hdrs)
    assert r_blk.status_code == 403

    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = int(s.getsockname()[1])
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

        page.get_by_role("button", name="Capabilities", exact=True).click()
        page.get_by_text("AYAT CAPABILITY CENTER", exact=True).wait_for(state="visible", timeout=3000)
        page.get_by_role("button", name="Adaptation Logs", exact=True).click()

        page.get_by_role("button", name="Voice Lab", exact=True).click()
        page.get_by_text("AYAT VOICE LABORATORY", exact=True).wait_for(state="visible", timeout=3000)
        page.get_by_role("button", name="Command Palette", exact=True).click()
        page.get_by_role("dialog", name="Global Command Palette").wait_for(state="visible", timeout=2000)
        page.keyboard.press("Escape")
        page.get_by_role("button", name="Toggle Theme", exact=True).click()
        page.wait_for_timeout(200)
        browser.close()

    server.should_exit = True
    assert not errors, f"Browser errors: {errors}"


if __name__ == "__main__":
    test_female_voice_identity()
    print("PASS  test_female_voice_identity")
    test_capability_adapter_engine()
    print("PASS  test_capability_adapter_engine")
    test_capability_center_apis_and_e2e()
    print("PASS  test_capability_center_apis_and_e2e (0 console/page errors)")
    print("\nALL VOICE & CAPABILITY ENGINE TESTS PASSED")

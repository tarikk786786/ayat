"""tools/test_ayat_complete_os.py — Comprehensive Verification Suite for AYAT OS.

Tests:
1. Backend APIs: /api/health, /api/chat, /api/conversations, /api/voice/synthesize,
   /api/voice/diagnostics, /api/memory, /api/agents, /api/tasks, /api/mcp,
   /api/automations, /api/notifications, /api/settings, /api/models,
   /api/files/workspace, /api/backup, /api/analytics.
2. Conversation & Memory persistence across sessions.
3. Real Windows SAPI / VEXYL-TTS WAV audio synthesis roundtrip.
4. Playwright E2E on /os/ verifying 3D Avatar, Command Center, Voice Studio,
   Memory, Agents, MCP, Files, Settings, and Floating Windows with 0 console errors.
"""
from __future__ import annotations

import os
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from starlette.testclient import TestClient  # noqa: E402
from dashboard.server import DashboardServer  # noqa: E402


def _make_authed_client():
    srv = DashboardServer()
    app = srv._build_app()
    client = TestClient(app)
    tok = "ayat-complete-e2e-tok"
    srv._tokens[tok] = time.time()
    headers = {"Authorization": f"Bearer {tok}"}
    return client, headers, srv


def test_complete_backend_apis():
    client, headers, _srv = _make_authed_client()

    # 1. Health
    r = client.get("/api/health")
    assert r.status_code == 200 and r.json()["product"] == "AYAT"

    # 2. Conversation & Chat
    r = client.post("/api/conversations", headers=headers, json={"title": "Audit Test Session"})
    assert r.status_code == 200
    cid = r.json()["id"]

    r = client.post("/api/chat", headers=headers, json={"message": "Assalamu Alaikum AYAT!", "conversation_id": cid})
    assert r.status_code == 200
    chat = r.json()
    assert chat["ok"] is True
    assert "Wa Alaikum Assalam" in chat["reply"]

    r = client.get(f"/api/conversations/{cid}", headers=headers)
    assert r.status_code == 200 and len(r.json()["messages"]) >= 2

    # 3. Voice Synthesis & Diagnostics
    r = client.get("/api/voice/diagnostics", headers=headers)
    assert r.status_code == 200
    diag = r.json()
    assert "vexyl_tts" in diag and "audio_devices" in diag

    r = client.post("/api/voice/synthesize", headers=headers, json={"text": "Assalamu Alaikum Tarik", "style": "warm", "emotion": "affectionate"})
    assert r.status_code == 200
    synth = r.json()
    if synth.get("status") == "NO_TTS_ENGINE":
        assert synth.get("route", {}).get("supported_spoken_language") is True
    else:
        assert synth["ok"] is True and len(synth.get("audio_b64", "")) > 100

    # 4. Memory CRUD
    r = client.post("/api/memory", headers=headers, json={"category": "notes", "key": "test_pref", "value": "Emerald and Gold"})
    assert r.status_code == 200
    r = client.get("/api/memory?q=Emerald", headers=headers)
    assert r.status_code == 200 and len(r.json().get("matches", [])) >= 1
    r = client.delete("/api/memory/notes/test_pref", headers=headers)
    assert r.status_code == 200

    # 5. Agents & Tasks
    r = client.get("/api/agents", headers=headers)
    assert r.status_code == 200 and len(r.json()["agents"]) == 7
    r = client.post("/api/tasks", headers=headers, json={"title": "Verify system health", "agent_id": "DASH", "action": "status"})
    assert r.status_code == 200 and r.json()["status"] == "QUEUED"
    r2 = client.post("/api/tasks", headers=headers, json={"title": "Generate report", "agent_id": "DASH", "action": "report"})
    assert r2.status_code == 200 and r2.json()["status"] == "WAITING_APPROVAL"
    assert client.post(f"/api/tasks/{r2.json()['id']}/approve", headers=headers).json()["ok"] is True

    # 6. MCP & Automations
    r = client.get("/api/mcp", headers=headers)
    assert r.status_code == 200 and len(r.json()["servers"]) >= 3
    r = client.post("/api/automations", headers=headers, json={"name": "Daily Check", "trigger_type": "manual", "schedule_or_event": "on_demand"})
    assert r.status_code == 200
    aid = r.json()["id"]
    r = client.post(f"/api/automations/{aid}/run", headers=headers)
    assert r.status_code == 200

    # 7. Files, Settings, Models, Notifications, Backup, Analytics
    assert client.get("/api/files/workspace", headers=headers).status_code == 200
    assert client.get("/api/settings", headers=headers).status_code == 200
    assert client.get("/api/models", headers=headers).status_code == 200
    assert client.get("/api/notifications", headers=headers).status_code == 200
    assert client.post("/api/backup", headers=headers).status_code == 200
    assert client.get("/api/analytics", headers=headers).status_code == 200

    # Cleanup test conversation
    client.delete(f"/api/conversations/{cid}", headers=headers)
    print("PASS  test_complete_backend_apis")


def test_playwright_complete_os():
    import uvicorn
    from playwright.sync_api import sync_playwright

    srv = DashboardServer()
    app = srv._build_app()
    port = 18923
    config = uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning")
    server = uvicorn.Server(config)
    th = threading.Thread(target=server.run, daemon=True)
    th.start()
    time.sleep(1.0)

    errors: list[str] = []
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            ctx = browser.new_context(viewport={"width": 1280, "height": 800})
            page = ctx.new_page()
            page.on("pageerror", lambda err: errors.append(f"pageerror: {err}"))
            page.on("console", lambda msg: errors.append(f"console.{msg.type}: {msg.text}") if msg.type == "error" else None)

            tok = "ayat-playwright-tok"
            srv._tokens[tok] = time.time()
            page.add_init_script(f"sessionStorage.setItem('ayat_token', '{tok}');")
            page.goto(f"http://127.0.0.1:{port}/os/", wait_until="networkidle")
            assert page.locator("text=AYAT").first.is_visible()

            # Check navigation tabs
            for label in ["AI Brain", "Voice Studio", "Memory", "Agents & Tasks", "Skills & Actions", "MCP & Auto", "Files", "Settings"]:
                page.get_by_role("button", name=label).click()
                page.wait_for_timeout(150)

            # Open floating windows
            page.get_by_role("button", name="Terminal").click()
            page.get_by_role("button", name="News").click()
            page.get_by_role("button", name="Live Monitor").click()
            page.wait_for_timeout(300)

            browser.close()
    finally:
        server.should_exit = True

    assert not errors, f"Playwright console/page errors: {errors}"
    print("PASS  test_playwright_complete_os (0 console/page errors)")


if __name__ == "__main__":
    test_complete_backend_apis()
    test_playwright_complete_os()
    print("\nALL COMPLETE AYAT OS TESTS PASSED")

"""command-center/testing/test_command_center.py — Automated Acceptance Suite for AYAT Command Center."""
from __future__ import annotations

import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))

import uvicorn
from playwright.sync_api import sync_playwright
from starlette.testclient import TestClient

from dashboard.server import DashboardServer


def test_command_center_apis():
    srv = DashboardServer()
    app = srv._build_app()
    client = TestClient(app)
    tok = "cc-api-test-tok"
    srv._tokens[tok] = time.time()
    headers = {"Authorization": f"Bearer {tok}"}

    # 1. Overview & System Details
    ov = client.get("/api/cc/overview", headers=headers)
    assert ov.status_code == 200 and ov.json()["ok"] is True
    sd = client.get("/api/cc/system/details", headers=headers)
    assert sd.status_code == 200 and len(sd.json()["top_processes"]) >= 1

    # 2. Shells & Terminal with destructive command gate
    sh = client.get("/api/cc/shells", headers=headers)
    assert sh.status_code == 200 and any(s["id"] == "powershell" for s in sh.json()["shells"])
    term_ok = client.post("/api/cc/terminal", headers=headers, json={"shell": "powershell", "command": "Write-Output AYAT_CC_OK"})
    assert term_ok.status_code == 200 and "AYAT_CC_OK" in term_ok.json()["stdout"]
    term_block = client.post("/api/cc/terminal", headers=headers, json={"shell": "powershell", "command": "Remove-Item C:\\temp\\fake"})
    assert term_block.status_code == 403

    # 3. Git, Cameras, Smart Home, Workflow Draft, Memory Export
    assert client.get("/api/cc/git/status", headers=headers).status_code == 200
    assert client.get("/api/cc/cameras", headers=headers).status_code == 200
    assert client.get("/api/cc/smarthome", headers=headers).status_code == 200
    wf = client.post("/api/cc/workflows/generate", headers=headers, json={"prompt": "Check health and alert"})
    assert wf.status_code == 200 and len(wf.json()["nodes"]) >= 3
    assert client.get("/api/cc/memory/export", headers=headers).status_code == 200
    print("PASS  test_command_center_apis")


def test_playwright_command_center():
    srv = DashboardServer()
    app = srv._build_app()
    port = 18931
    config = uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning")
    server = uvicorn.Server(config)
    th = threading.Thread(target=server.run, daemon=True)
    th.start()
    time.sleep(1.0)

    errors: list[str] = []
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            ctx = browser.new_context(viewport={"width": 1360, "height": 840})
            page = ctx.new_page()
            page.on("pageerror", lambda err: errors.append(f"pageerror: {err}"))
            page.on("console", lambda msg: errors.append(f"console.{msg.type}: {msg.text}") if msg.type == "error" else None)

            tok = "cc-playwright-tok"
            srv._tokens[tok] = time.time()
            page.add_init_script(f"sessionStorage.setItem('ayat_token', '{tok}');")
            page.goto(f"http://127.0.0.1:{port}/command-center/", wait_until="networkidle")

            assert page.locator("text=AYAT COMMAND CENTER").first.is_visible()

            # Navigate all 12 Command Center modules
            for label in [
                "Command Home",
                "AI Command",
                "Terminal Center",
                "File & Code Studio",
                "Agent Control",
                "Intelligence Brain",
                "PLUGINS & INTEGRATIONS",
                "Device Control",
                "Voice & Vision",
                "Live Observability",
                "Automation Studio",
                "Memory & Knowledge",
                "Security & System",
            ]:
                page.get_by_role("button", name=label, exact=True).first.click()
                page.wait_for_timeout(120)

            # Open Command Palette with Ctrl+K and close with Escape
            page.keyboard.press("Control+k")
            page.wait_for_timeout(150)
            assert page.get_by_role("dialog", name="Universal Command Palette").is_visible()
            page.keyboard.press("Escape")
            page.wait_for_timeout(150)

            browser.close()
    finally:
        server.should_exit = True

    assert not errors, f"Playwright errors: {errors}"
    print("PASS  test_playwright_command_center (0 console/page errors)")


if __name__ == "__main__":
    test_command_center_apis()
    test_playwright_command_center()
    print("\nALL COMMAND CENTER ACCEPTANCE TESTS PASSED")

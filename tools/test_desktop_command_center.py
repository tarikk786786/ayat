"""tools/test_desktop_command_center.py — End-to-End Verification for AYAT Desktop Command Center."""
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

from core.desktop_services import (
    execute_terminal,
    fetch_news,
    list_devices,
    list_events,
    log_event,
    redact_secrets,
    register_device,
    revoke_device,
)
from dashboard.server import DashboardServer


def test_backend_services():
    assert redact_secrets("token=sk-1234567890abcdef") == "token=[REDACTED]"
    r_ok = execute_terminal("Write-Output 'AYAT_PS_OK'")
    assert r_ok["ok"] and "AYAT_PS_OK" in r_ok["stdout"]

    r_blk = execute_terminal("Remove-Item C:\\nonexistent_file.txt", approved=False)
    assert not r_blk["ok"] and r_blk["status"] == "APPROVAL_REQUIRED"

    ev = log_event("test", "suite", "OK", "secret=ghp_1234567890abcdef")
    assert "[REDACTED]" in ev["detail"]
    assert len(list_events(limit=5)) >= 1

    dev = register_device("Pixel Test", kind="Android")
    assert dev["ok"] and dev["status"] == "CONNECTED"
    assert any(d["device_id"] == dev["device_id"] for d in list_devices())
    assert revoke_device(dev["device_id"])["ok"]

    news = fetch_news("World", limit=3)
    assert "category" in news and "source" in news

    srv = DashboardServer()
    client = TestClient(srv._build_app())
    assert client.post("/api/terminal/run", json={"command": "Get-Date"}).status_code == 401
    tok = "cmd-tok"
    srv._tokens[tok] = time.time()
    assert client.post("/api/terminal/run", json={"command": "Remove-Item x"}, headers={"Authorization": f"Bearer {tok}"}).status_code == 403


def test_playwright_floating_windows():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = int(s.getsockname()[1])

    srv = DashboardServer()
    tok = "e2e-win-tok"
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

        page.get_by_role("button", name="Terminal", exact=True).click()
        page.get_by_label("PowerShell Command").fill("Write-Output 'AYAT_WIN_E2E'")
        page.get_by_role("button", name="Run", exact=True).click()
        page.locator("text=AYAT_WIN_E2E").wait_for(state="visible", timeout=5000)

        page.get_by_role("button", name="Logs", exact=True).click()
        page.get_by_text("Logs & Activity Center", exact=True).wait_for(state="visible", timeout=3000)
        browser.close()

    server.should_exit = True
    assert not errors, f"Browser errors: {errors}"


if __name__ == "__main__":
    test_backend_services()
    print("PASS  test_backend_services")
    test_playwright_floating_windows()
    print("PASS  test_playwright_floating_windows (0 console/page errors)")
    print("\nALL DESKTOP COMMAND CENTER TESTS PASSED")

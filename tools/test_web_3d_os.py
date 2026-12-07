"""tools/test_web_3d_os.py — Playwright E2E test for AYAT 3D Web OS (/os/)."""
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
from dashboard.server import DashboardServer


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def run_e2e():
    srv = DashboardServer()
    tok = "e2e-ayat-token"
    srv._tokens[tok] = time.time()
    app = srv._build_app()
    port = _free_port()

    config = uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning")
    server = uvicorn.Server(config)
    t = threading.Thread(target=server.run, daemon=True)
    t.start()
    time.sleep(1.2)

    errors: list[str] = []
    out_png = Path(r"C:\Users\tarik\.gemini\antigravity\brain\e31138c4-fc30-4221-a9a5-1a088b14f84f\scratch\screenshots\web_3d_os.png")
    out_png.parent.mkdir(parents=True, exist_ok=True)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1280, "height": 800})
        page.on("pageerror", lambda exc: errors.append(f"PAGEERROR: {exc}"))
        page.on("console", lambda msg: errors.append(f"CONSOLE_ERR: {msg.text}") if msg.type == "error" else None)

        page.goto(f"http://127.0.0.1:{port}/os/", wait_until="networkidle")
        page.evaluate(f"sessionStorage.setItem('jarvis_token', '{tok}')")
        page.reload(wait_until="networkidle")

        assert "AYAT" in page.title()
        assert page.locator("text=BACKEND CONNECTED").is_visible()

        page.get_by_role("button", name="AI Brain").click()
        page.locator("text=Conversation Brain").wait_for(state="visible", timeout=3000)

        page.get_by_role("button", name="Skills & Actions").click()
        page.locator("text=islamic_knowledge").wait_for(state="visible", timeout=3000)

        page.screenshot(path=str(out_png))

        # Horizontal overflow gate at desktop (1280x800) and mobile (390x844)
        desktop_ov = page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
        assert desktop_ov <= 0, f"Desktop horizontal overflow: {desktop_ov}px"

        page.set_viewport_size({"width": 390, "height": 844})
        page.wait_for_timeout(200)
        mobile_ov = page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
        assert mobile_ov <= 0, f"Mobile horizontal overflow: {mobile_ov}px"
        browser.close()

    server.should_exit = True
    assert not errors, f"Browser errors: {errors}"
    print("PASS  Playwright E2E AYAT 3D Web OS (/os/) — 0 console/page errors")


if __name__ == "__main__":
    run_e2e()

"""tools/test_smart_home_and_marketplace.py — E2E Verification for Smart Home & API Marketplace."""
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

from core.api_marketplace import (
    INDEXED_REPOS,
    classify_pricing,
    generate_templates,
    parse_markdown_catalog,
    search_marketplace,
    toggle_favorite,
)
from core.smart_home import (
    control_device,
    create_automation,
    emergency_stop,
    get_smarthome_status,
    pair_device,
    parse_smarthome_voice_command,
)
from dashboard.server import DashboardServer


def test_smarthome_and_marketplace_units():
    # Smart Home pairing, Hinglish voice commands, and security gates
    pair_device("light.bedroom_main", "Bedroom Light", room="Bedroom", category="light", initial_state="on")
    pair_device("climate.bedroom_ac", "Bedroom AC", room="Bedroom", category="climate", initial_state="on")
    pair_device("lock.front_door", "Front Door Lock", room="Entrance", category="lock", initial_state="locked")

    r_off = parse_smarthome_voice_command("AYAT bedroom ki light band karo")
    assert r_off["ok"] and r_off["intent"] == "turn_off"

    r_ac = parse_smarthome_voice_command("AC 24 degree pe set karo")
    assert r_ac["ok"] and r_ac["temperature"] == 24

    r_lock_blocked = control_device("lock.front_door", "unlock", approved=False)
    assert not r_lock_blocked["ok"] and r_lock_blocked["status"] == "APPROVAL_REQUIRED"

    r_auto_blocked = create_automation("auto_night", "Night Lights", "time", "22:00", "turn_off", approved=False)
    assert not r_auto_blocked["ok"] and r_auto_blocked["status"] == "APPROVAL_REQUIRED"

    assert emergency_stop()["status"] == "AUTOMATIONS_PAUSED"
    assert len(get_smarthome_status()["devices"]) >= 3

    # API Marketplace 7 repos, parser, pricing tiers, templates
    assert len(INDEXED_REPOS) == 7
    assert classify_pricing("No", "Open weather") == "free_no_key"
    assert classify_pricing("apiKey", "Indie music") == "free_with_key"
    parsed = parse_markdown_catalog("## Weather\n| [Open-Meteo](https://api.open-meteo.com) | Free weather | No | Yes |", "test-repo")
    assert len(parsed) == 1 and parsed[0]["category"] == "Weather"

    res = search_marketplace(q="Radio", pricing="free_no_key")
    assert res["ok"] and len(res["items"]) >= 1
    aid = res["items"][0]["api_id"]
    assert toggle_favorite(aid)["ok"]
    tpl = generate_templates(aid)
    assert tpl["ok"] and "urllib.request" in tpl["python"] and "fetch(" in tpl["typescript"]


def test_smarthome_and_marketplace_apis():
    srv = DashboardServer()
    client = TestClient(srv._build_app())
    assert client.get("/api/smarthome/status").status_code == 401
    assert client.get("/api/marketplace/search").status_code == 401

    tok = "iot-mkt-tok"
    srv._tokens[tok] = time.time()
    hdrs = {"Authorization": f"Bearer {tok}"}

    assert client.get("/api/smarthome/status", headers=hdrs).status_code == 200
    assert client.get("/api/marketplace/search", headers=hdrs).status_code == 200
    r_blk = client.post("/api/smarthome/control", json={"entity_id": "lock.front_door", "service": "unlock", "approved": False}, headers=hdrs)
    assert r_blk.status_code == 403


def test_playwright_smarthome_and_marketplace():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = int(s.getsockname()[1])

    srv = DashboardServer()
    tok = "e2e-iot-tok"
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

        page.get_by_role("button", name="Smart Home", exact=True).click()
        page.get_by_text("AYAT SMART HOME & IoT", exact=True).wait_for(state="visible", timeout=3000)
        page.get_by_label("Smart Home Voice Command").fill("Check karo kaunsa device offline hai")
        page.get_by_role("button", name="Execute", exact=True).click()
        page.wait_for_timeout(300)

        page.get_by_role("button", name="API Market", exact=True).click()
        page.get_by_text("AYAT API MARKETPLACE", exact=True).wait_for(state="visible", timeout=3000)
        page.get_by_label("Search API Marketplace").fill("Radio")
        page.get_by_role("button", name="Search", exact=True).click()
        page.wait_for_timeout(300)

        browser.close()

    server.should_exit = True
    assert not errors, f"Browser errors: {errors}"


if __name__ == "__main__":
    test_smarthome_and_marketplace_units()
    print("PASS  test_smarthome_and_marketplace_units")
    test_smarthome_and_marketplace_apis()
    print("PASS  test_smarthome_and_marketplace_apis")
    test_playwright_smarthome_and_marketplace()
    print("PASS  test_playwright_smarthome_and_marketplace (0 console/page errors)")
    print("\nALL SMART HOME & API MARKETPLACE TESTS PASSED")

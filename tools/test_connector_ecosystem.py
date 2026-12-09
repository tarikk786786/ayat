"""tools/test_connector_ecosystem.py — Acceptance Tests for AYAT Universal Plugin & Connector Ecosystem."""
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

from core.connector_ecosystem import (
    CONNECTOR_CATEGORIES,
    build_my_own_connector,
    execute_connector_tool,
    get_connector_center_state,
    import_mcp_connector,
    import_openapi_connector,
    list_dynamic_tools,
    revoke_connector_secret,
    rollback_connector,
    store_connector_secret,
    toggle_connector,
)
from dashboard.server import DashboardServer


def test_connector_acceptance():
    assert len(CONNECTOR_CATEGORIES) >= 25

    # 1. Connect MCP server
    mcp = import_mcp_connector("Filesystem Local", "npx -y @modelcontextprotocol/server-filesystem", transport="stdio")
    assert mcp["ok"]

    # 2. Import REST API via OpenAPI spec
    oa = import_openapi_connector("Weather Sample", {
        "servers": [{"url": "https://api.open-meteo.com/v1"}],
        "paths": {
            "/forecast": {"get": {"operationId": "getForecast", "summary": "Get weather forecast"}},
            "/alert": {"post": {"operationId": "sendAlert", "summary": "Send weather alert"}},
        },
    }, category="Weather & Environment")
    assert oa["ok"] and len(oa["tools_added"]) == 2

    # 3. Build My Own Connector (approval gate + creation)
    blk_nl = build_my_own_connector("Connect my Android phone notifications and battery", approved=False)
    assert not blk_nl["ok"] and blk_nl["status"] == "APPROVAL_REQUIRED"
    ok_nl = build_my_own_connector("Connect my Android phone notifications and battery", approved=True)
    assert ok_nl["ok"]

    # 4. Credentials stored securely (masked) & revoked
    sec = store_connector_secret(oa["connector_id"], "API_KEY", "super-secret-value-123")
    assert sec["masked"] == "***"
    st = get_connector_center_state()
    assert "super-secret-value-123" not in str(st)
    assert revoke_connector_secret(oa["connector_id"], "API_KEY")["ok"]

    # 5. Dynamic tool discovery & permission enforcement
    tools = list_dynamic_tools()
    assert any(t["tool_id"] == f"{oa['connector_id']}.getforecast" for t in tools)
    r_write_blk = execute_connector_tool(f"{oa['connector_id']}.sendalert", {}, approved=False)
    assert not r_write_blk["ok"] and r_write_blk["status"] == "APPROVAL_REQUIRED"
    r_read_ok = execute_connector_tool(f"{oa['connector_id']}.getforecast", {"city": "Cuttack"})
    assert r_read_ok["ok"]

    # 6. Enable/disable & rollback
    assert toggle_connector(oa["connector_id"], False)["status"] == "disabled"
    r_dis = execute_connector_tool(f"{oa['connector_id']}.getforecast", {})
    assert not r_dis["ok"] and r_dis["status"] == "DISABLED"
    assert toggle_connector(oa["connector_id"], True)["status"] == "connected"
    assert rollback_connector(oa["connector_id"])["ok"]


def test_connector_apis_and_e2e():
    srv = DashboardServer()
    client = TestClient(srv._build_app())
    assert client.get("/api/connectors/center").status_code == 401

    tok = "conn-e2e-tok"
    srv._tokens[tok] = time.time()
    hdrs = {"Authorization": f"Bearer {tok}"}

    assert client.get("/api/connectors/center", headers=hdrs).status_code == 200
    # Client-supplied approved=True on /api/connectors/build is ignored (fail-closed -> 403)
    assert client.post("/api/connectors/build", json={"description": "Connect Android phone", "approved": True}, headers=hdrs).status_code == 403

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

        page.get_by_role("button", name="Plugins", exact=True).click()
        page.get_by_text("AYAT PLUGIN & CONNECTOR CENTER", exact=True).wait_for(state="visible", timeout=3000)
        page.get_by_role("button", name="Build My Own Connector", exact=True).click()
        page.get_by_label("Build My Own Connector Prompt").fill("Connect my Android phone battery")
        page.get_by_role("button", name="Plan Connector", exact=True).click()
        page.get_by_role("button", name="Approve & Build Connector", exact=True).wait_for(state="visible", timeout=3000)
        page.get_by_role("button", name="Approve & Build Connector", exact=True).click()
        page.wait_for_timeout(300)
        page.get_by_role("button", name="Audit & Logs", exact=True).click()
        page.wait_for_timeout(200)
        browser.close()

    server.should_exit = True
    assert not errors, f"Browser errors: {errors}"


if __name__ == "__main__":
    test_connector_acceptance()
    print("PASS  test_connector_acceptance")
    test_connector_apis_and_e2e()
    print("PASS  test_connector_apis_and_e2e (0 console/page errors)")
    print("\nALL CONNECTOR ECOSYSTEM TESTS PASSED")

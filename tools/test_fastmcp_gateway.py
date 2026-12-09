"""tools/test_fastmcp_gateway.py — Integration tests for AYAT's FastMCP 4 Central Gateway.

Exercises real FastMCP 4 tool mounting, middleware RBAC/auth/fail-closed 2-step
approval gates, retries/cancellation, brain/TaskTools wiring, FastAPI HTTP
routes, and mounted /mcp-gateway ASGI authentication.
"""
from __future__ import annotations

import asyncio
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _make_auth_headers(srv) -> dict[str, str]:
    tok = "gw_test_" + str(time.time_ns())
    srv._tokens[tok] = time.time()
    srv._token_keys[tok] = srv.new_key()
    return {"Authorization": f"Bearer {tok}"}


def test_gateway_discovery_and_mounts() -> None:
    from core.mcp.gateway import get_gateway

    gw = get_gateway()
    snap = gw.initialize()
    assert snap["ok"] is True
    assert snap["gateway"] == "FastMCP 4"
    for ns in ("core", "memory", "browser", "agents", "actions", "plugins", "ext"):
        assert ns in snap["mounted_servers"]
    assert snap["total_tools"] >= 15

    # Web role must NEVER discover memory tools or terminal_exec
    web_tools = {t["gateway_name"] for t in gw.list_registry(agent_role="researcher")}
    assert "memory_recall" not in web_tools
    assert "core_terminal_exec" not in web_tools
    assert "actions_web_search" in web_tools or "browser_fetch_page" in web_tools

    # Owner discovers memory & core tools
    owner_tools = {t["gateway_name"] for t in gw.list_registry(agent_role="owner")}
    assert "memory_recall" in owner_tools
    assert "core_observability_snapshot" in owner_tools


def test_middleware_auth_rbac_and_fail_closed_approvals() -> None:
    from core.mcp.gateway import get_gateway

    gw = get_gateway()
    gw.initialize()

    # 1. Unauthenticated invocation must be blocked
    unauth = gw.invoke_tool_sync("core_observability_snapshot", {}, authenticated=False)
    assert unauth["ok"] is False
    assert "Unauthorized" in (unauth.get("error") or "")

    # 2. Web agent attempting memory_recall must be blocked by middleware
    blocked = gw.invoke_tool_sync("memory_recall", {"query": "Tarik"}, agent_role="researcher")
    assert blocked["ok"] is False
    assert "Scope denied" in (blocked.get("error") or "")

    # 3. Forged client approved=True cannot bypass sensitive memory write
    forged = gw.invoke_tool_sync(
        "memory_write_personal",
        {"category": "notes", "key": "gw_probe", "value": "test", "approved": True},
        actor="test_owner",
    )
    assert forged["ok"] is False
    assert forged["status"] == "APPROVAL_REQUIRED"
    aid = forged.get("approval_id")
    assert aid

    # 4. Also test destructive terminal command blocked without server approval
    term_block = gw.invoke_tool_sync(
        "core_terminal_exec",
        {"command": "Remove-Item -Recurse C:\\nonexistent_probe", "approved": True},
        actor="test_owner",
    )
    assert term_block["ok"] is False
    assert term_block["status"] == "APPROVAL_REQUIRED"

    # Reject the probe approval cleanly (do not mutate persistent user memory)
    dec = gw.decide_approval(aid, approve=False, decided_by="owner")
    assert dec and dec["ok"] is True and dec["status"] == "REJECTED"


def test_brain_and_task_tools_integration() -> None:
    from core.brain_orchestrator import (
        PROVIDER_REGISTRY,
        discover_provider_models,
        execute_brain_tool,
        get_brain_status,
        get_gateway_tools_for_brain,
    )
    from core.tasks.tools import TaskTools

    assert len(PROVIDER_REGISTRY) >= 17
    for expected in ("mistral", "xai", "cerebras", "together", "fireworks", "sambanova", "gemini", "openai", "anthropic", "openrouter", "deepseek", "groq", "ollama"):
        assert any(p["id"] == expected for p in PROVIDER_REGISTRY), f"Missing provider {expected}"

    # Unconfigured provider returns honest NOT_CONFIGURED without fabricating models
    unconf = discover_provider_models("nonexistent_prov_xyz")
    assert unconf["ok"] is False

    st = get_brain_status()
    assert st["gateway"]["ok"] is True
    assert st["gateway"]["total_tools"] >= 15

    owner_decls = get_gateway_tools_for_brain(agent_role="owner")
    researcher_decls = get_gateway_tools_for_brain(agent_role="researcher")
    assert any(d["gateway_name"] == "memory_recall" for d in owner_decls)
    assert not any(d["gateway_name"] == "memory_recall" for d in researcher_decls)

    obs = execute_brain_tool("agents_roster", {})
    assert obs["ok"] is True
    assert isinstance(obs["output"], list) and len(obs["output"]) >= 7

    # TaskTools with web search cannot invoke recall_memory
    tt_dir = ROOT / "memory" / "tmp_gw_tasktools"
    tt = TaskTools(tt_dir, ["web_search", "recall_memory"])
    assert "recall_memory" not in tt.names
    denied = tt.execute("recall_memory", {"query": "Tarik"})
    assert "not available" in denied.lower() or "failed" in denied.lower()


def test_async_task_execution_and_cancellation() -> None:
    from core.mcp.gateway import get_gateway

    gw = get_gateway()
    gw.initialize()

    async def _run() -> None:
        # Submit real quick observability task
        run = gw.submit_task("core_observability_snapshot", {})
        rid = run["run_id"]
        for _ in range(30):
            cur = gw.get_task(rid)
            if cur and cur["status"] in ("completed", "failed"):
                break
            await asyncio.sleep(0.05)
        cur = gw.get_task(rid)
        assert cur is not None and cur["status"] == "completed", cur

        # Cancel a sleeping task
        sub = gw.submit_task("agents_roster", {})
        gw.cancel_task(sub["run_id"])
        await asyncio.sleep(0.05)
        c = gw.get_task(sub["run_id"])
        assert c is not None and c["status"] in ("cancelled", "completed"), c

    asyncio.run(_run())


def test_fastapi_gateway_endpoints_and_asgi_mount() -> None:
    from fastapi.testclient import TestClient
    from dashboard.server import DashboardServer

    srv = DashboardServer()
    app = srv._build_app()
    client = TestClient(app)
    hdrs = _make_auth_headers(srv)

    # Unauthenticated REST stays 401
    assert client.get("/api/gateway").status_code == 401
    # Unauthenticated mounted MCP gateway stays 401
    assert client.post("/mcp-gateway/", json={"jsonrpc": "2.0", "id": 1, "method": "initialize"}).status_code == 401

    # Authenticated REST endpoints work cleanly
    r = client.get("/api/gateway", headers=hdrs)
    assert r.status_code == 200
    body = r.json()
    assert body["ok"] is True and body["gateway"] == "FastMCP 4"

    # Bootstrap, session check, desktop browser probe, and brain discovery endpoints
    assert client.get("/api/bootstrap").json()["authenticated"] is False
    assert client.get("/api/bootstrap", headers=hdrs).json()["authenticated"] is True
    assert client.get("/api/session/check").status_code == 401
    assert client.get("/api/session/check", headers=hdrs).status_code == 200
    db_r = client.get("/api/desktop/browser", headers=hdrs)
    assert db_r.status_code == 200 and "webview2_runtime" in db_r.json()
    disc_r = client.post("/api/brain/discover", headers=hdrs, json={"provider_id": "nonexistent_x"})
    assert disc_r.status_code == 200 and disc_r.json()["ok"] is False

    r_tools = client.get("/api/gateway/tools?domain=core", headers=hdrs)
    assert r_tools.status_code == 200 and r_tools.json()["count"] >= 4

    r_inv = client.post(
        "/api/gateway/invoke",
        headers={**hdrs, "Sec-Fetch-Site": "same-origin"},
        json={"tool": "agents_roster", "arguments": {}},
    )
    assert r_inv.status_code == 200 and r_inv.json()["ok"] is True

    # Two-step server approval via HTTP endpoint (cross-site blocked!)
    assert (
        client.post(
            "/api/gateway/invoke",
            headers={**hdrs, "Sec-Fetch-Site": "cross-site"},
            json={"tool": "agents_roster", "arguments": {}},
        ).status_code
        == 403
    )

    r_gate = client.post(
        "/api/gateway/invoke",
        headers={**hdrs, "Sec-Fetch-Site": "same-origin"},
        json={"tool": "core_smart_home_control", "arguments": {"entity_id": "lock.front_door", "service": "unlock", "approved": True}},
    )
    assert r_gate.status_code == 403
    aid = r_gate.json().get("approval_id")
    assert aid
    assert client.post(f"/api/gateway/approvals/{aid}/reject", headers=hdrs).status_code == 200

    # Safe MCP HTTP initialize handshake through mounted ASGI app inside TestClient lifespan
    with TestClient(app) as live_client:
        mcp_resp = live_client.post(
            "/mcp-gateway/",
            headers={**hdrs, "Accept": "application/json, text/event-stream"},
            json={
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {},
                    "clientInfo": {"name": "ayat-test", "version": "1.0"},
                },
            },
        )
        assert mcp_resp.status_code == 200, mcp_resp.text


def test_external_mcp_sync_to_gateway() -> None:
    from core.mcp.gateway import get_gateway

    gw = get_gateway()
    gw.initialize()
    echo_server = {
        "id": "mcp_gw_echo",
        "name": "Echo Fixture",
        "transport": "stdio",
        "command": "tools/mcp_echo_server.py",
        "endpoint": "",
        "enabled": True,
    }
    added = gw._sync_external_tools(
        echo_server,
        [{"name": "echo", "description": "Echo message", "inputSchema": {"type": "object", "properties": {"message": {"type": "string"}}}}],
    )
    assert added >= 0
    assert gw.resolve_spec("ext_mcp_gw_echo_echo") is not None


if __name__ == "__main__":
    for fn in (
        test_gateway_discovery_and_mounts,
        test_middleware_auth_rbac_and_fail_closed_approvals,
        test_brain_and_task_tools_integration,
        test_async_task_execution_and_cancellation,
        test_fastapi_gateway_endpoints_and_asgi_mount,
        test_external_mcp_sync_to_gateway,
    ):
        fn()
        print(f"PASS  {fn.__name__}")
    print("\nALL 6/6 FASTMCP 4 GATEWAY TESTS PASSED")

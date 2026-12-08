"""Activepieces MCP registration bridge for AYAT's honest MCP catalogue.

Full MCP tools/list over OAuth requires an interactive OAuth client session.
This module:
  - builds MCP URLs
  - probes health + OAuth discovery
  - upserts an mcp_servers row with honest status labels

Statuses used here:
  DISABLED      — gateway disabled in settings
  UNREACHABLE   — health failed
  REACHABLE     — /api/v1/health OK (instance up; MCP session not proven)
  REGISTERED    — catalogue entry only / OAuth discovery failed
  CONNECTED     — reserved for a future real MCP session health check;
                  never set from health alone
"""
from __future__ import annotations

from typing import Any

from core.integrations import http_client

MCP_SERVER_ID = "mcp_activepieces"


def mcp_urls(base_url: str, mcp_path: str = "/mcp/platform") -> dict[str, str]:
    base = base_url.rstrip("/")
    path = mcp_path if mcp_path.startswith("/") else f"/{mcp_path}"
    return {
        "platform": f"{base}/mcp/platform",
        "project": f"{base}/mcp",
        "configured": f"{base}{path}",
        "authorize": f"{base}/authorize",
        "token": f"{base}/token",
    }


def classify_status(*, enabled: bool, health_ok: bool, oauth_ok: bool) -> str:
    if not enabled:
        return "DISABLED"
    if not health_ok:
        return "UNREACHABLE"
    if health_ok and oauth_ok:
        # Instance + MCP OAuth surface are up. Still not a live tools/list session.
        return "REACHABLE"
    return "REGISTERED"


def upsert_mcp_row(
    *,
    base_url: str,
    mcp_path: str,
    enabled: bool,
    status: str,
    tools: list[str] | None = None,
) -> dict[str, Any]:
    from core.ayat_store import get_conn, list_mcp_servers

    urls = mcp_urls(base_url, mcp_path)
    endpoint = urls["configured"]
    tool_list = tools or [
        "ap_search_pieces",
        "ap_list_connections",
        "ap_list_flows",
        "ap_run_action",
        "ap_setup_guide",
    ]
    conn = get_conn()
    try:
        row = conn.execute("SELECT id FROM mcp_servers WHERE id = ?", (MCP_SERVER_ID,)).fetchone()
        now_tools = __import__("json").dumps(tool_list)
        if row:
            conn.execute(
                """
                UPDATE mcp_servers
                SET name = ?, transport = ?, endpoint = ?, command = ?, enabled = ?, status = ?, tools_json = ?
                WHERE id = ?
                """,
                (
                    "Activepieces Integrations MCP",
                    "http",
                    endpoint,
                    "core.integrations.mcp_bridge",
                    1 if enabled else 0,
                    status,
                    now_tools,
                    MCP_SERVER_ID,
                ),
            )
        else:
            import time

            conn.execute(
                """
                INSERT INTO mcp_servers
                (id, name, transport, endpoint, command, enabled, status, tools_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    MCP_SERVER_ID,
                    "Activepieces Integrations MCP",
                    "http",
                    endpoint,
                    "core.integrations.mcp_bridge",
                    1 if enabled else 0,
                    status,
                    now_tools,
                    time.time(),
                ),
            )
        conn.commit()
    finally:
        conn.close()
    servers = list_mcp_servers()
    return next((s for s in servers if s.get("id") == MCP_SERVER_ID), {"id": MCP_SERVER_ID, "status": status})


def probe_mcp_surface(base_url: str, mcp_path: str = "/mcp/platform") -> dict[str, Any]:
    health = http_client.health_check(base_url)
    oauth = http_client.oauth_discovery(base_url) if health.get("ok") else {
        "ok": False,
        "error": "skipped_health_failed",
    }
    return {
        "health": health,
        "oauth_discovery": oauth,
        "urls": mcp_urls(base_url, mcp_path),
        "note": (
            "REACHABLE means Activepieces is up and MCP OAuth metadata responded. "
            "CONNECTED requires a successful MCP initialize/tools/list with a user OAuth token — not claimed here."
        ),
    }

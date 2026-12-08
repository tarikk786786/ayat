"""Activepieces provider adapter — wraps the existing Phase-1 gateway modules."""
from __future__ import annotations

from typing import Any

from core.integrations import config, gateway, mcp_bridge

META = {
    "id": "activepieces",
    "display_name": "Activepieces",
    "role": "primary_flows_gateway",
    "open_source": True,
    "self_host": True,
    "managed_runtime": False,
    "mcp": True,
    "github": "https://github.com/activepieces/activepieces",
    "default_base_url": "http://localhost:8080",
    "default_mcp_path": "/mcp/platform",
    "honesty": (
        "Community/self-host friendly. AYAT uses it for flows, connections, and MCP. "
        "REACHABLE ≠ CONNECTED."
    ),
}


def probe() -> dict[str, Any]:
    status = gateway.get_gateway_status()
    return {
        "provider": META["id"],
        "meta": META,
        "status": status.get("status"),
        "enabled": bool(status.get("enabled")),
        "base_url": status.get("base_url"),
        "mcp_url": status.get("mcp_url"),
        "has_api_key": bool(status.get("has_api_key")),
        "connect_ui_url": status.get("connect_ui_url"),
        "detail": status,
        "ayat_holds_oauth_tokens": False,
    }


def save_config(**kwargs: Any) -> dict[str, Any]:
    public = gateway.save_gateway_config(**kwargs)
    return {"provider": META["id"], "config": public, "status": probe().get("status")}


def public_config() -> dict[str, Any]:
    return {"provider": META["id"], **config.public_settings(), **{k: META[k] for k in (
        "display_name", "open_source", "self_host", "managed_runtime", "mcp", "github", "honesty", "role"
    )}}

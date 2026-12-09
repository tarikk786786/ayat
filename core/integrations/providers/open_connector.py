"""OpenConnector (oomol-lab/open-connector) — open-source auth/actions gateway + MCP."""
from __future__ import annotations

from typing import Any

from core.integrations import audit
from core.integrations.providers import base

PROVIDER_ID = "open_connector"
MCP_SERVER_ID = "mcp_open_connector"
_TOKEN_NAME = "integrations.open_connector.runtime_token"

META = {
    "id": PROVIDER_ID,
    "display_name": "OpenConnector",
    "role": "actions_auth_gateway",
    "open_source": True,
    "self_host": True,
    "managed_runtime": True,  # OOMOL hosted also exists
    "license_note": "Modified Apache-2.0 (hosted connector SaaS needs commercial license from OOMOL)",
    "mcp": True,
    "github": "https://github.com/oomol-lab/open-connector",
    "default_base_url": "http://localhost:3000",
    "default_mcp_path": "/mcp",
    "surfaces": ["MCP", "SDK", "HTTP", "OpenAPI", "Web Console"],
    "honesty": (
        "Self-hostable open-source gateway (~1k+ providers / 10k+ actions). "
        "Probe uses /mcp/tools + /openapi.json. Never claims CONNECTED without a live MCP session."
    ),
}

_DEFAULTS = {
    "enabled": False,
    "base_url": META["default_base_url"],
    "mcp_path": META["default_mcp_path"],
    "runtime_token": "",
    "connect_ui_path": "/",
}


def _settings() -> dict[str, Any]:
    raw = {**_DEFAULTS, **base.load_provider_block(PROVIDER_ID)}
    raw["base_url"] = base.env_or(str(raw.get("base_url") or ""), "OPEN_CONNECTOR_URL").rstrip("/") or _DEFAULTS["base_url"]
    stored = str(raw.get("runtime_token") or "")
    raw["runtime_token"] = base.env_or(base.reveal_secret(stored, _TOKEN_NAME) if stored else "", "OPEN_CONNECTOR_RUNTIME_TOKEN")
    raw["enabled"] = bool(raw.get("enabled"))
    path = str(raw.get("mcp_path") or "/mcp")
    raw["mcp_path"] = path if path.startswith("/") else f"/{path}"
    return raw


def public_config() -> dict[str, Any]:
    s = _settings()
    return {
        "provider": PROVIDER_ID,
        "display_name": META["display_name"],
        "enabled": s["enabled"],
        "base_url": s["base_url"],
        "mcp_path": s["mcp_path"],
        "mcp_url": f"{s['base_url']}{s['mcp_path']}",
        "has_runtime_token": bool(s.get("runtime_token")),
        "connect_ui_url": f"{s['base_url']}{s.get('connect_ui_path') or '/'}",
        "ayat_holds_oauth_tokens": False,
        "credentials_storage": "open_connector_runtime",
        **{k: META[k] for k in (
            "open_source", "self_host", "managed_runtime", "mcp", "github", "honesty", "role",
            "license_note", "surfaces",
        )},
    }


def save_config(
    *,
    enabled: bool | None = None,
    base_url: str | None = None,
    mcp_path: str | None = None,
    runtime_token: str | None = None,
) -> dict[str, Any]:
    block = {**_DEFAULTS, **base.load_provider_block(PROVIDER_ID)}
    if enabled is not None:
        block["enabled"] = bool(enabled)
    if base_url is not None:
        block["base_url"] = str(base_url).strip().rstrip("/")
    if mcp_path is not None:
        path = str(mcp_path).strip() or "/mcp"
        block["mcp_path"] = path if path.startswith("/") else f"/{path}"
    if runtime_token is not None and str(runtime_token).strip():
        block["runtime_token"] = base.protect_secret(str(runtime_token), _TOKEN_NAME)
    base.save_provider_block(PROVIDER_ID, block)
    audit.audit("integration.config_updated", {"provider": PROVIDER_ID, "enabled": block.get("enabled")})
    return probe()


def probe() -> dict[str, Any]:
    public = public_config()
    s = _settings()
    if not s["enabled"]:
        base.upsert_mcp_catalogue(
            server_id=MCP_SERVER_ID,
            name="OpenConnector MCP",
            endpoint=public["mcp_url"],
            enabled=False,
            status="DISABLED",
            command="core.integrations.providers.open_connector",
            tools=["list_apps", "list_connections", "search_actions", "get_action_guide", "execute_action"],
        )
        return {
            "provider": PROVIDER_ID,
            "meta": META,
            "status": "DISABLED",
            **public,
            "health": {"ok": False, "error": "gateway_disabled"},
        }

    headers = {}
    if s.get("runtime_token"):
        headers["Authorization"] = f"Bearer {s['runtime_token']}"

    mcp_tools = base.probe_url(f"{s['base_url']}/mcp/tools", headers=headers or None)
    openapi = base.probe_url(f"{s['base_url']}/openapi.json", headers=headers or None)
    # Either surface proves the runtime is up; prefer MCP tools for mcp_surface_ok.
    health_ok = bool(mcp_tools.get("ok") or openapi.get("ok"))
    mcp_ok = bool(mcp_tools.get("ok"))
    status = base.classify_status(enabled=True, health_ok=health_ok, mcp_surface_ok=mcp_ok)
    row = base.upsert_mcp_catalogue(
        server_id=MCP_SERVER_ID,
        name="OpenConnector MCP",
        endpoint=public["mcp_url"],
        enabled=True,
        status=status,
        command="core.integrations.providers.open_connector",
        tools=["list_apps", "list_connections", "search_actions", "get_action_guide", "execute_action"],
    )
    audit.audit("integration.probe", {"provider": PROVIDER_ID, "status": status})
    return {
        "provider": PROVIDER_ID,
        "meta": META,
        "status": status,
        **public,
        "health": {
            "ok": health_ok,
            "mcp_tools": {k: mcp_tools.get(k) for k in ("ok", "url", "status_code", "error")},
            "openapi": {k: openapi.get(k) for k in ("ok", "url", "status_code", "error")},
        },
        "mcp": {"status": status, "server": row, "url": public["mcp_url"]},
        "note": META["honesty"],
    }

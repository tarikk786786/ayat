"""Composio adapter — honest about SDK-open / managed-runtime limits.

The public GitHub repo is the SDK/CLI (MIT). Tool catalog, OAuth custody, MCP
hosting, and execution live on Composio's managed backend (or enterprise/BYOC).
AYAT never pretends this is a fully open self-host hobby stack.
"""
from __future__ import annotations

from typing import Any

from core.integrations import audit, http_client
from core.integrations.providers import base

PROVIDER_ID = "composio"
MCP_SERVER_ID = "mcp_composio"
_KEY_NAME = "integrations.composio.api_key"

META = {
    "id": PROVIDER_ID,
    "display_name": "Composio",
    "role": "managed_toolkits_mcp",
    "open_source": "sdk_only",
    "self_host": "enterprise_sales_or_byoc",
    "managed_runtime": True,
    "mcp": True,
    "github": "https://github.com/ComposioHQ/composio",
    "default_base_url": "https://backend.composio.dev",
    "honesty": (
        "SDK/CLI are MIT open-source clients. The managed runtime (tool catalog, OAuth storage, "
        "execution, hosted MCP sessions) is proprietary. Self-host/BYOC requires Composio enterprise. "
        "Enable only with an API key; AYAT will not claim a local open runtime."
    ),
}

_DEFAULTS = {
    "enabled": False,
    "base_url": META["default_base_url"],
    "api_key": "",
    "mcp_url": "",  # optional session MCP URL from Composio dashboard/SDK
}


def _settings() -> dict[str, Any]:
    raw = {**_DEFAULTS, **base.load_provider_block(PROVIDER_ID)}
    raw["base_url"] = base.env_or(str(raw.get("base_url") or ""), "COMPOSIO_BASE_URL").rstrip("/") or _DEFAULTS["base_url"]
    stored = str(raw.get("api_key") or "")
    raw["api_key"] = base.env_or(
        base.reveal_secret(stored, _KEY_NAME) if stored else "",
        "COMPOSIO_API_KEY",
    )
    raw["mcp_url"] = str(raw.get("mcp_url") or "").rstrip("/")
    raw["enabled"] = bool(raw.get("enabled"))
    return raw


def public_config() -> dict[str, Any]:
    s = _settings()
    return {
        "provider": PROVIDER_ID,
        "display_name": META["display_name"],
        "enabled": s["enabled"],
        "base_url": s["base_url"],
        "mcp_url": s.get("mcp_url") or "",
        "has_api_key": bool(s.get("api_key")),
        "ayat_holds_oauth_tokens": False,
        "credentials_storage": "composio_managed_backend",
        "runtime_is_fully_open_source": False,
        **{k: META[k] for k in (
            "open_source", "self_host", "managed_runtime", "mcp", "github", "honesty", "role",
        )},
    }


def save_config(
    *,
    enabled: bool | None = None,
    base_url: str | None = None,
    api_key: str | None = None,
    mcp_url: str | None = None,
) -> dict[str, Any]:
    block = {**_DEFAULTS, **base.load_provider_block(PROVIDER_ID)}
    if enabled is not None:
        block["enabled"] = bool(enabled)
    if base_url is not None:
        block["base_url"] = str(base_url).strip().rstrip("/")
    if mcp_url is not None:
        block["mcp_url"] = str(mcp_url).strip().rstrip("/")
    if api_key is not None and str(api_key).strip():
        block["api_key"] = base.protect_secret(str(api_key), _KEY_NAME)
    base.save_provider_block(PROVIDER_ID, block)
    audit.audit("integration.config_updated", {"provider": PROVIDER_ID, "enabled": block.get("enabled")})
    return probe()


def probe() -> dict[str, Any]:
    public = public_config()
    s = _settings()
    endpoint = s.get("mcp_url") or f"{s['base_url']}/mcp"
    if not s["enabled"]:
        base.upsert_mcp_catalogue(
            server_id=MCP_SERVER_ID,
            name="Composio MCP (managed)",
            endpoint=endpoint,
            enabled=False,
            status="DISABLED",
            command="core.integrations.providers.composio",
            tools=[],
        )
        return {
            "provider": PROVIDER_ID,
            "meta": META,
            "status": "DISABLED",
            **public,
            "health": {"ok": False, "error": "gateway_disabled"},
        }

    if not s.get("api_key"):
        status = "REGISTERED"
        base.upsert_mcp_catalogue(
            server_id=MCP_SERVER_ID,
            name="Composio MCP (managed)",
            endpoint=endpoint,
            enabled=True,
            status=status,
            command="core.integrations.providers.composio",
            tools=[],
        )
        return {
            "provider": PROVIDER_ID,
            "meta": META,
            "status": status,
            **public,
            "health": {"ok": False, "error": "api_key_required_for_managed_probe"},
            "note": META["honesty"],
        }

    # Honest API probe — toolkits list (v3-ish). Failure stays UNREACHABLE, never CONNECTED.
    url = f"{s['base_url'].rstrip('/')}/api/v3/toolkits"
    result = http_client._request(  # noqa: SLF001
        "GET",
        url,
        headers={"x-api-key": s["api_key"], "Authorization": f"Bearer {s['api_key']}"},
        timeout=8.0,
    )
    if not result.get("ok"):
        # Fallback older path
        alt = http_client._request(  # noqa: SLF001
            "GET",
            f"{s['base_url'].rstrip('/')}/api/v1/apps",
            headers={"x-api-key": s["api_key"]},
            timeout=8.0,
        )
        result = alt if alt.get("ok") else result

    health_ok = bool(result.get("ok"))
    mcp_ok = bool(s.get("mcp_url"))
    status = base.classify_status(enabled=True, health_ok=health_ok, mcp_surface_ok=mcp_ok and health_ok)
    # Even with mcp_url set we only mark REACHABLE if API is up — still not CONNECTED.
    row = base.upsert_mcp_catalogue(
        server_id=MCP_SERVER_ID,
        name="Composio MCP (managed)",
        endpoint=endpoint,
        enabled=True,
        status=status,
        command="core.integrations.providers.composio",
        tools=["composio_session_mcp"],
    )
    audit.audit("integration.probe", {"provider": PROVIDER_ID, "status": status, "managed": True})
    toolkits = []
    data = result.get("data")
    if isinstance(data, dict):
        toolkits = data.get("items") or data.get("data") or data.get("toolkits") or []
    elif isinstance(data, list):
        toolkits = data
    preview = []
    for t in (toolkits or [])[:12]:
        if isinstance(t, dict):
            preview.append({"slug": t.get("slug") or t.get("key") or t.get("name"), "name": t.get("name")})
        elif isinstance(t, str):
            preview.append({"slug": t, "name": t})
    return {
        "provider": PROVIDER_ID,
        "meta": META,
        "status": status,
        **public,
        "health": {
            "ok": health_ok,
            "status_code": result.get("status_code", 0),
            "error": result.get("error", ""),
            "url": url,
        },
        "toolkits_preview": preview,
        "mcp": {"status": status, "server": row, "url": endpoint},
        "note": META["honesty"],
        "runtime_is_fully_open_source": False,
    }

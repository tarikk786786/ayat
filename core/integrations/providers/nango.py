"""Nango — open-source OAuth/token platform with optional Management MCP."""
from __future__ import annotations

from typing import Any

from core.integrations import audit, http_client
from core.integrations.providers import base

PROVIDER_ID = "nango"
MCP_SERVER_ID = "mcp_nango"
_SECRET_NAME = "integrations.nango.secret_key"

META = {
    "id": PROVIDER_ID,
    "display_name": "Nango",
    "role": "oauth_token_platform",
    "open_source": True,
    "self_host": True,
    "managed_runtime": True,  # Nango Cloud also exists
    "mcp": True,
    "github": "https://github.com/NangoHQ/nango",
    "default_base_url": "http://localhost:3003",
    "default_mcp_url": "",  # Management MCP needs a distinct hostname when self-hosted
    "honesty": (
        "Self-hostable OAuth + sync/actions platform (~1,500 APIs). "
        "Management MCP requires a dedicated hostname (NANGO_MANAGEMENT_MCP_SERVER_URL). "
        "Cloud MCP at api.nango.dev/mcp needs secret key + provider-config-key + connection-id headers."
    ),
}

_DEFAULTS = {
    "enabled": False,
    "base_url": META["default_base_url"],
    "mcp_url": "",
    "secret_key": "",
    "connect_ui_path": "/",
}


def _settings() -> dict[str, Any]:
    raw = {**_DEFAULTS, **base.load_provider_block(PROVIDER_ID)}
    raw["base_url"] = base.env_or(str(raw.get("base_url") or ""), "NANGO_SERVER_URL", "NANGO_URL").rstrip("/") or _DEFAULTS["base_url"]
    stored = str(raw.get("secret_key") or "")
    raw["secret_key"] = base.env_or(
        base.reveal_secret(stored, _SECRET_NAME) if stored else "",
        "NANGO_SECRET_KEY",
        "NANGO_SECRET",
    )
    raw["mcp_url"] = base.env_or(str(raw.get("mcp_url") or "").rstrip("/"), "NANGO_MANAGEMENT_MCP_SERVER_URL", "NANGO_MCP_URL")
    raw["enabled"] = bool(raw.get("enabled"))
    return raw


def public_config() -> dict[str, Any]:
    s = _settings()
    mcp_url = s.get("mcp_url") or ""
    return {
        "provider": PROVIDER_ID,
        "display_name": META["display_name"],
        "enabled": s["enabled"],
        "base_url": s["base_url"],
        "mcp_url": mcp_url,
        "has_secret_key": bool(s.get("secret_key")),
        "connect_ui_url": f"{s['base_url']}{s.get('connect_ui_path') or '/'}",
        "ayat_holds_oauth_tokens": False,
        "credentials_storage": "nango_encrypted_connections",
        **{k: META[k] for k in (
            "open_source", "self_host", "managed_runtime", "mcp", "github", "honesty", "role",
        )},
    }


def save_config(
    *,
    enabled: bool | None = None,
    base_url: str | None = None,
    mcp_url: str | None = None,
    secret_key: str | None = None,
) -> dict[str, Any]:
    block = {**_DEFAULTS, **base.load_provider_block(PROVIDER_ID)}
    if enabled is not None:
        block["enabled"] = bool(enabled)
    if base_url is not None:
        block["base_url"] = str(base_url).strip().rstrip("/")
    if mcp_url is not None:
        block["mcp_url"] = str(mcp_url).strip().rstrip("/")
    if secret_key is not None and str(secret_key).strip():
        block["secret_key"] = base.protect_secret(str(secret_key), _SECRET_NAME)
    base.save_provider_block(PROVIDER_ID, block)
    audit.audit("integration.config_updated", {"provider": PROVIDER_ID, "enabled": block.get("enabled")})
    return probe()


def _list_integrations(base_url: str, secret_key: str) -> dict[str, Any]:
    if not secret_key:
        return {"ok": False, "error": "secret_key_missing", "integrations": []}
    # Nango public API: GET /config lists integration configurations
    url = f"{base_url.rstrip('/')}/config"
    result = http_client._request(  # noqa: SLF001
        "GET",
        url,
        headers={"Authorization": f"Bearer {secret_key}"},
        timeout=8.0,
    )
    if not result.get("ok"):
        # Older/alternate path
        alt = http_client._request(  # noqa: SLF001
            "GET",
            f"{base_url.rstrip('/')}/integrations",
            headers={"Authorization": f"Bearer {secret_key}"},
            timeout=8.0,
        )
        if not alt.get("ok"):
            return {
                "ok": False,
                "error": result.get("error") or alt.get("error") or "list_failed",
                "integrations": [],
            }
        result = alt
    data = result.get("data")
    rows = []
    if isinstance(data, dict):
        rows = data.get("configs") or data.get("data") or data.get("integrations") or []
    elif isinstance(data, list):
        rows = data
    cleaned = []
    for row in rows or []:
        if not isinstance(row, dict):
            continue
        cleaned.append(
            {
                "unique_key": row.get("unique_key") or row.get("provider_config_key") or row.get("id"),
                "provider": row.get("provider"),
                "display_name": row.get("display_name") or row.get("unique_key"),
            }
        )
    return {"ok": True, "integrations": cleaned}


def probe() -> dict[str, Any]:
    public = public_config()
    s = _settings()
    mcp_endpoint = s.get("mcp_url") or f"{s['base_url']}/mcp"
    if not s["enabled"]:
        base.upsert_mcp_catalogue(
            server_id=MCP_SERVER_ID,
            name="Nango MCP",
            endpoint=mcp_endpoint,
            enabled=False,
            status="DISABLED",
            command="core.integrations.providers.nango",
            tools=[],
        )
        return {
            "provider": PROVIDER_ID,
            "meta": META,
            "status": "DISABLED",
            **public,
            "health": {"ok": False, "error": "gateway_disabled"},
            "integrations": {"ok": False, "integrations": []},
        }

    health = base.probe_url(f"{s['base_url']}/health")
    if not health.get("ok"):
        # Some builds expose readiness on /
        health = base.probe_url(s["base_url"])
    mcp_ok = False
    mcp_probe = {"ok": False, "error": "mcp_url_not_configured"}
    if s.get("mcp_url"):
        mcp_probe = base.probe_url(f"{s['mcp_url'].rstrip('/')}/mcp")
        # /mcp may require POST; treat 4xx with a response as surface-up except connection errors
        mcp_ok = bool(mcp_probe.get("ok")) or int(mcp_probe.get("status_code") or 0) in (401, 405, 406)
    integ = _list_integrations(s["base_url"], s.get("secret_key") or "")
    health_ok = bool(health.get("ok")) or bool(integ.get("ok"))
    status = base.classify_status(enabled=True, health_ok=health_ok, mcp_surface_ok=mcp_ok)
    row = base.upsert_mcp_catalogue(
        server_id=MCP_SERVER_ID,
        name="Nango MCP",
        endpoint=mcp_endpoint,
        enabled=True,
        status=status,
        command="core.integrations.providers.nango",
        tools=["nango_actions_via_mcp"],
    )
    audit.audit("integration.probe", {"provider": PROVIDER_ID, "status": status})
    return {
        "provider": PROVIDER_ID,
        "meta": META,
        "status": status,
        **public,
        "health": {
            "ok": health_ok,
            "probe": {k: health.get(k) for k in ("ok", "url", "status_code", "error")},
            "mcp_probe": {k: mcp_probe.get(k) for k in ("ok", "url", "status_code", "error")},
        },
        "integrations": integ,
        "mcp": {"status": status, "server": row, "url": mcp_endpoint},
        "note": META["honesty"],
    }

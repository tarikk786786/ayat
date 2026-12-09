"""Activepieces gateway settings — stored via config_manager; secrets via secretstore."""
from __future__ import annotations

import os
from typing import Any

from core import secretstore

_CFG_KEY = "integrations"
_AP_KEY = "activepieces"
_API_KEY_NAME = "integrations.activepieces.api_key"
_WEBHOOK_SECRET_NAME = "integrations.activepieces.webhook_secret"

DEFAULTS: dict[str, Any] = {
    "enabled": False,
    "base_url": "http://localhost:8080",
    "mcp_path": "/mcp/platform",
    "project_id": "",
    "api_key": "",
    "webhook_secret": "",
    "allowed_pieces": [],  # empty = all curated
    "connect_ui_path": "/connections",
}


def _load_raw() -> dict[str, Any]:
    try:
        from memory.config_manager import load_api_keys

        cfg = load_api_keys() or {}
        block = (cfg.get(_CFG_KEY) or {}).get(_AP_KEY) or {}
        if isinstance(block, dict):
            return dict(block)
    except Exception:
        pass
    return {}


def get_settings() -> dict[str, Any]:
    """Public settings with secrets revealed only for in-process use (never log)."""
    raw = {**DEFAULTS, **_load_raw()}
    env_url = (os.environ.get("ACTIVEPIECES_URL") or "").strip()
    if env_url:
        raw["base_url"] = env_url.rstrip("/")
    env_key = (os.environ.get("ACTIVEPIECES_API_KEY") or "").strip()
    stored_key = str(raw.get("api_key") or "")
    if env_key:
        raw["api_key"] = env_key
    elif stored_key:
        raw["api_key"] = secretstore.reveal(stored_key, _API_KEY_NAME) or stored_key
    stored_wh = str(raw.get("webhook_secret") or "")
    env_wh = (os.environ.get("ACTIVEPIECES_WEBHOOK_SECRET") or "").strip()
    if env_wh:
        raw["webhook_secret"] = env_wh
    elif stored_wh:
        raw["webhook_secret"] = secretstore.reveal(stored_wh, _WEBHOOK_SECRET_NAME) or stored_wh
    raw["base_url"] = str(raw.get("base_url") or DEFAULTS["base_url"]).rstrip("/")
    raw["mcp_path"] = str(raw.get("mcp_path") or DEFAULTS["mcp_path"])
    if not str(raw["mcp_path"]).startswith("/"):
        raw["mcp_path"] = "/" + raw["mcp_path"]
    raw["enabled"] = bool(raw.get("enabled"))
    raw["project_id"] = str(raw.get("project_id") or "")
    raw["allowed_pieces"] = list(raw.get("allowed_pieces") or [])
    return raw


def public_settings() -> dict[str, Any]:
    """Safe for API responses — never includes raw secrets."""
    s = get_settings()
    return {
        "enabled": s["enabled"],
        "base_url": s["base_url"],
        "mcp_path": s["mcp_path"],
        "mcp_url": f"{s['base_url']}{s['mcp_path']}",
        "project_id": s["project_id"],
        "has_api_key": bool(s.get("api_key")),
        "has_webhook_secret": bool(s.get("webhook_secret")),
        "allowed_pieces": s["allowed_pieces"],
        "connect_ui_url": f"{s['base_url']}{s.get('connect_ui_path') or '/connections'}",
        "credentials_storage": "activepieces_encrypted_connections",
        "ayat_holds_oauth_tokens": False,
    }


def save_settings(
    *,
    enabled: bool | None = None,
    base_url: str | None = None,
    mcp_path: str | None = None,
    project_id: str | None = None,
    api_key: str | None = None,
    webhook_secret: str | None = None,
    allowed_pieces: list[str] | None = None,
) -> dict[str, Any]:
    from memory.config_manager import load_api_keys, save_api_keys

    cfg = load_api_keys() or {}
    integ = dict(cfg.get(_CFG_KEY) or {})
    ap = {**DEFAULTS, **(integ.get(_AP_KEY) or {})}
    if enabled is not None:
        ap["enabled"] = bool(enabled)
    if base_url is not None:
        ap["base_url"] = str(base_url).strip().rstrip("/")
    if mcp_path is not None:
        path = str(mcp_path).strip() or "/mcp/platform"
        if not path.startswith("/"):
            path = "/" + path
        ap["mcp_path"] = path
    if project_id is not None:
        ap["project_id"] = str(project_id).strip()
    if api_key is not None:
        key = str(api_key).strip()
        ap["api_key"] = secretstore.protect(key, _API_KEY_NAME) if key else ""
    if webhook_secret is not None:
        wh = str(webhook_secret).strip()
        ap["webhook_secret"] = secretstore.protect(wh, _WEBHOOK_SECRET_NAME) if wh else ""
    if allowed_pieces is not None:
        ap["allowed_pieces"] = [str(x).strip() for x in allowed_pieces if str(x).strip()]
    integ[_AP_KEY] = ap
    cfg[_CFG_KEY] = integ
    save_api_keys(cfg)
    return public_settings()

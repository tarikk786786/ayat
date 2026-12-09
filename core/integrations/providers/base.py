"""Shared helpers for integration provider adapters."""
from __future__ import annotations

import os
from typing import Any

from core import secretstore
from core.integrations import http_client


def classify_status(*, enabled: bool, health_ok: bool, mcp_surface_ok: bool = False) -> str:
    if not enabled:
        return "DISABLED"
    if not health_ok:
        return "UNREACHABLE"
    if health_ok and mcp_surface_ok:
        return "REACHABLE"
    return "REGISTERED"


def load_provider_block(provider_id: str) -> dict[str, Any]:
    try:
        from memory.config_manager import load_api_keys

        cfg = load_api_keys() or {}
        block = ((cfg.get("integrations") or {}).get("providers") or {}).get(provider_id) or {}
        if isinstance(block, dict):
            return dict(block)
    except Exception:
        pass
    return {}


def save_provider_block(provider_id: str, block: dict[str, Any]) -> dict[str, Any]:
    from memory.config_manager import load_api_keys, save_api_keys

    cfg = load_api_keys() or {}
    integ = dict(cfg.get("integrations") or {})
    providers = dict(integ.get("providers") or {})
    providers[provider_id] = block
    integ["providers"] = providers
    cfg["integrations"] = integ
    save_api_keys(cfg)
    return block


def protect_secret(value: str, name: str) -> str:
    value = (value or "").strip()
    if not value:
        return ""
    return secretstore.protect(value, name)


def reveal_secret(stored: str, name: str) -> str:
    stored = str(stored or "")
    if not stored:
        return ""
    return secretstore.reveal(stored, name) or stored


def env_or(stored: str, *env_names: str) -> str:
    for name in env_names:
        val = (os.environ.get(name) or "").strip()
        if val:
            return val
    return stored


def probe_url(url: str, *, headers: dict[str, str] | None = None, timeout: float = 4.0) -> dict[str, Any]:
    result = http_client._request("GET", url, headers=headers, timeout=timeout)  # noqa: SLF001 — shared probe
    return {
        "ok": bool(result.get("ok")),
        "url": url,
        "status_code": result.get("status_code", 0),
        "error": result.get("error", ""),
        "payload": result.get("data") if result.get("ok") else None,
    }


def upsert_mcp_catalogue(
    *,
    server_id: str,
    name: str,
    endpoint: str,
    enabled: bool,
    status: str,
    command: str,
    tools: list[str] | None = None,
) -> dict[str, Any]:
    import json
    import time

    from core.ayat_store import get_conn, list_mcp_servers

    tool_list = tools or []
    conn = get_conn()
    try:
        row = conn.execute("SELECT id FROM mcp_servers WHERE id = ?", (server_id,)).fetchone()
        payload = (
            name,
            "http",
            endpoint,
            command,
            1 if enabled else 0,
            status,
            json.dumps(tool_list),
        )
        if row:
            conn.execute(
                """
                UPDATE mcp_servers
                SET name=?, transport=?, endpoint=?, command=?, enabled=?, status=?, tools_json=?
                WHERE id=?
                """,
                (*payload, server_id),
            )
        else:
            conn.execute(
                """
                INSERT INTO mcp_servers
                (id, name, transport, endpoint, command, enabled, status, tools_json, created_at)
                VALUES (?,?,?,?,?,?,?,?,?)
                """,
                (server_id, *payload, time.time()),
            )
        conn.commit()
    finally:
        conn.close()
    servers = list_mcp_servers()
    return next((s for s in servers if s.get("id") == server_id), {"id": server_id, "status": status})

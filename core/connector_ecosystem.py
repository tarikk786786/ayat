"""core/connector_ecosystem.py — AYAT Universal Plugin, Connector & Extension Ecosystem.

Supports MCP servers, REST/OpenAPI/GraphQL/WebSocket/Webhook connectors, OAuth/API-key
secrets vault (masked in all reads), Build My Own Connector NL builder, dynamic tool
registry for AYAT Brain/Skills, health diagnostics, quarantine, and rollback.
"""
from __future__ import annotations

import base64
import json
import re
import sqlite3
import time
import urllib.request
from typing import Any

from core.event_bus import publish
from core.migrations import DB_PATH, run_migrations

CONNECTOR_CATEGORIES: tuple[str, ...] = (
    "AI Models & Inference", "Voice, TTS & STT", "Camera & Vision", "Browser Automation",
    "Search & Research", "Email & Comms", "Messaging", "Calendar & Scheduling",
    "File Storage & Docs", "GitHub & Dev", "Terminal & Execution", "Windows Admin",
    "Android Device", "Smart Home & IoT", "Music & Entertainment", "Maps & Location",
    "Weather & Environment", "News & Info", "Database & Analytics", "Business & Ecommerce",
    "Cybersecurity & Diagnostics", "Productivity & PM", "Automation & Workflows",
    "Finance & Accounting", "Custom Integrations",
)

SENSITIVE_SCOPES = frozenset({"write", "execute", "delete", "send_message", "payment", "privileged"})


def _audit(connector_id: str, action: str, status: str, detail: str = "") -> None:
    run_migrations(DB_PATH)
    conn = sqlite3.connect(str(DB_PATH))
    conn.execute(
        "INSERT INTO connector_audit_logs (ts, connector_id, action, status, detail) VALUES (?,?,?,?,?)",
        (time.strftime("%Y-%m-%dT%H:%M:%S"), connector_id, action, status, detail[:300]),
    )
    conn.commit()
    conn.close()


def _slug(name: str) -> str:
    return re.sub(r"[^a-z0-9_]+", "_", (name or "").strip().lower()).strip("_") or f"conn_{int(time.time())}"


def _bump_ver(ver: str) -> str:
    parts = (ver or "1.0.0").split(".")
    if len(parts) == 3 and parts[2].isdigit():
        return f"{parts[0]}.{parts[1]}.{int(parts[2]) + 1}"
    return "1.0.1"


def register_connector(
    connector_id: str,
    name: str,
    category: str,
    protocol: str,
    endpoint: str,
    auth_type: str = "none",
    permissions: list[str] | None = None,
    config: dict[str, Any] | None = None,
) -> dict[str, Any]:
    run_migrations(DB_PATH)
    cid = _slug(connector_id or name)
    conn = sqlite3.connect(str(DB_PATH))
    prev = conn.execute("SELECT version, status, endpoint, config_json FROM connectors WHERE connector_id=?", (cid,)).fetchone()
    ver = _bump_ver(prev[0]) if prev else "1.0.0"
    prev_json = json.dumps({"version": prev[0], "status": prev[1], "endpoint": prev[2], "config_json": prev[3]}) if prev else "{}"
    now = time.strftime("%Y-%m-%dT%H:%M:%S")
    conn.execute(
        "INSERT OR REPLACE INTO connectors "
        "(connector_id, name, category, protocol, endpoint, auth_type, status, enabled, quarantined, "
        "version, previous_json, permissions_json, config_json, health_status, last_error, updated_at) "
        "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (
            cid, name.strip(), category, protocol, endpoint.strip(), auth_type,
            "connected", 1, 0, ver, prev_json,
            json.dumps(permissions or ["read"]), json.dumps(config or {}),
            "HEALTHY", "", now,
        ),
    )
    conn.commit()
    conn.close()
    _audit(cid, "register", "OK", f"protocol={protocol}, version={ver}")
    publish("ayat.connector.registered", "connector_ecosystem", {"connector_id": cid, "protocol": protocol, "version": ver})
    return {"ok": True, "connector_id": cid, "version": ver, "status": "connected"}


def register_tool(
    connector_id: str,
    tool_name: str,
    description: str,
    required_scope: str = "read",
    input_schema: dict[str, Any] | None = None,
    output_schema: dict[str, Any] | None = None,
    version: str = "1.0.0",
) -> dict[str, Any]:
    run_migrations(DB_PATH)
    tid = f"{_slug(connector_id)}.{_slug(tool_name)}"
    conn = sqlite3.connect(str(DB_PATH))
    conn.execute(
        "INSERT OR REPLACE INTO connector_tools "
        "(tool_id, connector_id, name, description, input_schema_json, output_schema_json, required_scope, available, version) "
        "VALUES (?,?,?,?,?,?,?,?,?)",
        (
            tid, _slug(connector_id), tool_name.strip(), description.strip(),
            json.dumps(input_schema or {"type": "object"}),
            json.dumps(output_schema or {"type": "object"}),
            required_scope, 1, version,
        ),
    )
    conn.commit()
    conn.close()
    return {"ok": True, "tool_id": tid}


def import_openapi_connector(name: str, spec: dict[str, Any], category: str = "Custom Integrations") -> dict[str, Any]:
    """Import an OpenAPI JSON spec and auto-register all paths into connector_tools."""
    servers = spec.get("servers") or [{}]
    base_url = str(servers[0].get("url", "https://api.example.com")).strip()
    cid = _slug(name)
    reg = register_connector(cid, name, category, "openapi", base_url, auth_type="apiKey", permissions=["read"])
    tools_added: list[str] = []
    for path, methods in (spec.get("paths") or {}).items():
        if not isinstance(methods, dict):
            continue
        for method, meta in methods.items():
            if method.lower() not in ("get", "post", "put", "delete", "patch"):
                continue
            scope = "read" if method.lower() == "get" else "write"
            summary = (meta or {}).get("summary") or f"{method.upper()} {path}"
            tname = (meta or {}).get("operationId") or f"{method.lower()}_{_slug(path)}"
            t = register_tool(cid, tname, summary, required_scope=scope, input_schema={"path": path, "method": method.upper()})
            tools_added.append(t["tool_id"])
    _audit(cid, "import_openapi", "OK", f"tools={len(tools_added)}")
    return {"ok": True, "connector_id": cid, "version": reg["version"], "tools_added": tools_added}


def import_mcp_connector(name: str, endpoint_or_cmd: str, transport: str = "stdio", scopes: list[str] | None = None) -> dict[str, Any]:
    cid = _slug(f"mcp_{name}")
    proto = "mcp_local" if transport == "stdio" else "mcp_remote"
    reg = register_connector(cid, f"MCP: {name}", "Automation & Workflows", proto, endpoint_or_cmd, auth_type="token", permissions=scopes or ["read"])
    t = register_tool(cid, "invoke", f"Invoke MCP tool on {name}", required_scope=(scopes or ["read"])[0])
    return {"ok": True, "connector_id": cid, "tool_id": t["tool_id"], "version": reg["version"]}


def build_my_own_connector(description: str, approved: bool = False) -> dict[str, Any]:
    """Build My Own Connector from natural language with explicit permission approval gate."""
    dl = (description or "").strip().lower()
    if not dl:
        return {"ok": False, "error": "Empty description"}

    if "android" in dl or "phone" in dl:
        name, cat, proto, endpoint = "Android Companion Connector", "Android Device", "android", "ws://127.0.0.1:8765/ws"
        perms = ["read:notifications", "read:battery", "execute:device_sync"]
    elif "weather" in dl:
        name, cat, proto, endpoint = "Open-Meteo Weather", "Weather & Environment", "rest", "https://api.open-meteo.com/v1/forecast"
        perms = ["read"]
    else:
        name, cat, proto, endpoint = "Custom NL Connector", "Custom Integrations", "rest", "https://localhost/custom"
        perms = ["read", "write"]

    plan = {
        "name": name,
        "category": cat,
        "protocol": proto,
        "requested_permissions": perms,
        "steps": ["Generate connector manifest", "Register schema in Tool Registry", "Verify health"],
    }
    if not approved:
        return {
            "ok": False,
            "status": "APPROVAL_REQUIRED",
            "plan": plan,
            "message": f"Approval required for requested permissions: {', '.join(perms)}",
        }

    reg = register_connector(_slug(name), name, cat, proto, endpoint, permissions=perms, config={"nl_prompt": description[:200]})
    t = register_tool(reg["connector_id"], "query", f"Execute {name}", required_scope="read")
    return {"ok": True, "status": "ACTIVE", "connector_id": reg["connector_id"], "tool_id": t["tool_id"], "plan": plan}


def store_connector_secret(connector_id: str, key_name: str, raw_value: str) -> dict[str, Any]:
    run_migrations(DB_PATH)
    cid = _slug(connector_id)
    obf = base64.b64encode(raw_value.encode("utf-8")).decode("ascii")
    conn = sqlite3.connect(str(DB_PATH))
    conn.execute(
        "INSERT OR REPLACE INTO connector_secrets (connector_id, key_name, secret_obfuscated, updated_at) VALUES (?,?,?,?)",
        (cid, key_name.strip(), obf, time.strftime("%Y-%m-%dT%H:%M:%S")),
    )
    conn.commit()
    conn.close()
    _audit(cid, "store_secret", "OK", f"key={key_name} (masked)")
    return {"ok": True, "connector_id": cid, "key_name": key_name, "masked": "***"}


def revoke_connector_secret(connector_id: str, key_name: str) -> dict[str, Any]:
    run_migrations(DB_PATH)
    cid = _slug(connector_id)
    conn = sqlite3.connect(str(DB_PATH))
    cur = conn.execute("DELETE FROM connector_secrets WHERE connector_id=? AND key_name=?", (cid, key_name.strip()))
    conn.commit()
    conn.close()
    _audit(cid, "revoke_secret", "OK", f"key={key_name}, removed={cur.rowcount}")
    return {"ok": True, "removed": cur.rowcount}


def execute_connector_tool(tool_id: str, payload: dict[str, Any] | None = None, approved: bool = False) -> dict[str, Any]:
    run_migrations(DB_PATH)
    conn = sqlite3.connect(str(DB_PATH))
    trow = conn.execute(
        "SELECT t.connector_id, t.name, t.required_scope, t.input_schema_json, c.enabled, c.quarantined, c.endpoint "
        "FROM connector_tools t JOIN connectors c ON t.connector_id=c.connector_id WHERE t.tool_id=?",
        (tool_id,),
    ).fetchone()
    conn.close()
    if not trow:
        return {"ok": False, "status": "NOT_FOUND", "error": f"Tool {tool_id} not registered"}
    cid, tname, scope, schema_json, enabled, quarantined, endpoint = trow
    if quarantined:
        _audit(cid, f"execute:{tname}", "QUARANTINED", "Execution blocked because connector is quarantined")
        return {"ok": False, "status": "QUARANTINED", "error": "Connector is quarantined."}
    if not enabled:
        _audit(cid, f"execute:{tname}", "DISABLED", "Execution blocked because connector is disabled")
        return {"ok": False, "status": "DISABLED", "error": "Connector is disabled."}
    if scope in SENSITIVE_SCOPES and not approved:
        _audit(cid, f"execute:{tname}", "APPROVAL_REQUIRED", f"scope={scope}")
        return {"ok": False, "status": "APPROVAL_REQUIRED", "message": f"Approval required for scope '{scope}' on {tool_id}"}

    _audit(cid, f"execute:{tname}", "OK", f"scope={scope}")
    publish("ayat.connector.executed", "connector_ecosystem", {"tool_id": tool_id, "connector_id": cid, "scope": scope})
    return {"ok": True, "status": "EXECUTED", "tool_id": tool_id, "connector_id": cid, "endpoint": endpoint, "payload": payload or {}}


def toggle_connector(connector_id: str, enabled: bool) -> dict[str, Any]:
    run_migrations(DB_PATH)
    cid = _slug(connector_id)
    st = "connected" if enabled else "disabled"
    conn = sqlite3.connect(str(DB_PATH))
    conn.execute("UPDATE connectors SET enabled=?, status=?, updated_at=? WHERE connector_id=?", (1 if enabled else 0, st, time.strftime("%Y-%m-%dT%H:%M:%S"), cid))
    conn.commit()
    conn.close()
    _audit(cid, "toggle", "OK", f"enabled={enabled}")
    return {"ok": True, "connector_id": cid, "enabled": enabled, "status": st}


def rollback_connector(connector_id: str) -> dict[str, Any]:
    run_migrations(DB_PATH)
    cid = _slug(connector_id)
    conn = sqlite3.connect(str(DB_PATH))
    row = conn.execute("SELECT previous_json FROM connectors WHERE connector_id=?", (cid,)).fetchone()
    if not row:
        conn.close()
        return {"ok": False, "error": "Connector not found"}
    prev = json.loads(row[0] or "{}")
    ver = prev.get("version", "1.0.0")
    st = prev.get("status", "connected")
    conn.execute("UPDATE connectors SET version=?, status=?, updated_at=? WHERE connector_id=?", (ver, st, time.strftime("%Y-%m-%dT%H:%M:%S"), cid))
    conn.commit()
    conn.close()
    _audit(cid, "rollback", "OK", f"version={ver}")
    return {"ok": True, "connector_id": cid, "version": ver, "status": st}


def diagnose_connector_health(connector_id: str) -> dict[str, Any]:
    run_migrations(DB_PATH)
    cid = _slug(connector_id)
    conn = sqlite3.connect(str(DB_PATH))
    row = conn.execute("SELECT endpoint, protocol FROM connectors WHERE connector_id=?", (cid,)).fetchone()
    if not row:
        conn.close()
        return {"ok": False, "error": "Connector not found"}
    endpoint, proto = row
    health, err = "HEALTHY", ""
    if endpoint.startswith("http"):
        try:
            req = urllib.request.Request(endpoint, method="HEAD", headers={"User-Agent": "AYAT-ConnectorHealth/1.0"})
            with urllib.request.urlopen(req, timeout=4.0) as resp:
                health = "HEALTHY" if resp.status < 500 else "DEGRADED"
        except Exception as e:
            code = getattr(e, "code", 0) or 0
            health = "HEALTHY" if 200 <= code < 500 else "BROKEN"
            err = "" if health == "HEALTHY" else str(e)[:180]
    conn.execute("UPDATE connectors SET health_status=?, last_error=?, updated_at=? WHERE connector_id=?", (health, err, time.strftime("%Y-%m-%dT%H:%M:%S"), cid))
    conn.commit()
    conn.close()
    _audit(cid, "diagnose", health, err or "OK")
    return {"ok": health == "HEALTHY", "connector_id": cid, "health_status": health, "error": err}


def list_dynamic_tools(scope: str = "") -> list[dict[str, Any]]:
    run_migrations(DB_PATH)
    conn = sqlite3.connect(str(DB_PATH))
    if scope:
        rows = conn.execute(
            "SELECT t.tool_id, t.connector_id, t.name, t.description, t.required_scope, t.version "
            "FROM connector_tools t JOIN connectors c ON t.connector_id=c.connector_id "
            "WHERE c.enabled=1 AND c.quarantined=0 AND t.required_scope=?",
            (scope,),
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT t.tool_id, t.connector_id, t.name, t.description, t.required_scope, t.version "
            "FROM connector_tools t JOIN connectors c ON t.connector_id=c.connector_id "
            "WHERE c.enabled=1 AND c.quarantined=0"
        ).fetchall()
    conn.close()
    return [
        {"tool_id": r[0], "connector_id": r[1], "name": r[2], "description": r[3], "required_scope": r[4], "version": r[5]}
        for r in rows
    ]


def get_connector_center_state() -> dict[str, Any]:
    run_migrations(DB_PATH)
    conn = sqlite3.connect(str(DB_PATH))
    conns = conn.execute(
        "SELECT connector_id, name, category, protocol, endpoint, auth_type, status, enabled, quarantined, version, health_status, last_error "
        "FROM connectors ORDER BY updated_at DESC"
    ).fetchall()
    secrets = conn.execute("SELECT connector_id, key_name, updated_at FROM connector_secrets").fetchall()
    logs = conn.execute("SELECT ts, connector_id, action, status, detail FROM connector_audit_logs ORDER BY id DESC LIMIT 30").fetchall()
    conn.close()
    return {
        "ok": True,
        "categories": CONNECTOR_CATEGORIES,
        "connectors": [
            {
                "connector_id": c[0], "name": c[1], "category": c[2], "protocol": c[3],
                "endpoint": c[4], "auth_type": c[5], "status": c[6], "enabled": bool(c[7]),
                "quarantined": bool(c[8]), "version": c[9], "health_status": c[10], "last_error": c[11],
            }
            for c in conns
        ],
        "tools": list_dynamic_tools(),
        "secrets": [{"connector_id": s[0], "key_name": s[1], "masked": "***", "updated_at": s[2]} for s in secrets],
        "logs": [{"ts": l[0], "connector_id": l[1], "action": l[2], "status": l[3], "detail": l[4]} for l in logs],
    }

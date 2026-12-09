"""core/permission_broker.py — Central Capability Access & Permission Broker for AYAT.

Implements persistent permission state tracking (`unsupported`, `not_detected`,
`not_configured`, `prompt`, `granted`, `denied`, `revoked`, `expired`, `degraded`,
`connected`), location fallback policy, audit trail in SQLite, and central revoke/pause controls.
"""
from __future__ import annotations

import os
import platform
import sqlite3
import threading
import time
from pathlib import Path
from typing import Any

from core.event_bus import publish
from core.migrations import DB_PATH, run_migrations

PERMISSION_STATES = (
    "unsupported",
    "not_detected",
    "not_configured",
    "prompt",
    "granted",
    "denied",
    "revoked",
    "expired",
    "degraded",
    "connected",
)

_DEFAULT_GRANTS: dict[str, dict[str, Any]] = {
    "microphone": {"state": "prompt", "scope": "voice_input", "purpose": "Hinglish/Urdu speech recognition", "requester": "voice_pipeline", "updated_at": ""},
    "camera": {"state": "prompt", "scope": "user_initiated_vision", "purpose": "Opt-in visual perception", "requester": "perception_engine", "updated_at": ""},
    "location": {"state": "not_configured", "scope": "saved_place_only", "purpose": "Prayer/weather regional context", "requester": "islamic_knowledge", "updated_at": ""},
    "screen": {"state": "prompt", "scope": "user_initiated_capture", "purpose": "Opt-in screen assistance", "requester": "screen_processor", "updated_at": ""},
    "files": {"state": "granted", "scope": "workspace_only", "purpose": "Workspace file read/edit", "requester": "file_controller", "updated_at": ""},
    "browser": {"state": "granted", "scope": "dedicated_playwright_context", "purpose": "Isolated browser automation", "requester": "desktop_browser", "updated_at": ""},
    "smart_home": {"state": "not_configured", "scope": "ha_rest_local", "purpose": "Home Assistant local REST control", "requester": "smart_home", "updated_at": ""},
    "computer_control": {"state": "prompt", "scope": "approval_gated_actions", "purpose": "Window/input/system automation", "requester": "computer_control", "updated_at": ""},
    "integrations": {"state": "prompt", "scope": "approved_connectors_only", "purpose": "External APIs & Activepieces/MCP connectors", "requester": "integrations_hub", "updated_at": ""},
}

_LOCK = threading.RLock()


def _sync_from_db(db_path: Path = DB_PATH) -> dict[str, dict[str, Any]]:
    run_migrations(db_path)
    out = {k: dict(v) for k, v in _DEFAULT_GRANTS.items()}
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    try:
        rows = conn.execute(
            "SELECT capability, state, scope, purpose, requester, updated_at FROM permission_grants"
        ).fetchall()
        for r in rows:
            out[r["capability"]] = {
                "state": r["state"],
                "scope": r["scope"],
                "purpose": r["purpose"],
                "requester": r["requester"],
                "updated_at": r["updated_at"],
            }
    finally:
        conn.close()
    return out


def get_broker_inventory(db_path: Path = DB_PATH) -> dict[str, Any]:
    with _LOCK:
        out = _sync_from_db(db_path)
        if os.getenv("HA_URL") and os.getenv("HA_TOKEN") and out.get("smart_home", {}).get("state") == "not_configured":
            out["smart_home"] = {
                **out["smart_home"],
                "state": "connected",
                "updated_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
            }
        return {
            "ok": True,
            "platform": platform.system(),
            "valid_states": PERMISSION_STATES,
            "capabilities": out,
        }


def set_permission_state(
    capability: str,
    state: str,
    scope: str = "",
    *,
    purpose: str = "",
    requester: str = "user",
    actor: str = "owner",
    detail: str = "",
    db_path: Path = DB_PATH,
) -> dict[str, Any]:
    cap = (capability or "").strip().lower()
    st = (state or "").strip().lower()
    if not cap:
        return {"ok": False, "error": "Capability name required"}
    if st not in PERMISSION_STATES:
        return {"ok": False, "error": f"Invalid permission state: {st}"}

    with _LOCK:
        current_map = _sync_from_db(db_path)
        cur = current_map.get(cap, {"scope": scope or "default", "purpose": purpose, "requester": requester})
        new_scope = scope or cur.get("scope", "default")
        new_purpose = purpose or cur.get("purpose", "")
        new_requester = requester or cur.get("requester", "user")
        now = time.strftime("%Y-%m-%dT%H:%M:%S")

        conn = sqlite3.connect(str(db_path))
        try:
            conn.execute(
                """
                INSERT INTO permission_grants (capability, state, scope, purpose, requester, updated_at)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(capability) DO UPDATE SET
                    state=excluded.state,
                    scope=excluded.scope,
                    purpose=excluded.purpose,
                    requester=excluded.requester,
                    updated_at=excluded.updated_at
                """,
                (cap, st, new_scope, new_purpose, new_requester, now),
            )
            conn.execute(
                """
                INSERT INTO permission_audit_logs (ts, capability, action, state, actor, detail)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (now, cap, "set_permission_state", st, actor, (detail or new_scope)[:240]),
            )
            conn.commit()
        finally:
            conn.close()

        rec = {
            "state": st,
            "scope": new_scope,
            "purpose": new_purpose,
            "requester": new_requester,
            "updated_at": now,
        }
        publish(
            "ayat.permission.changed",
            "permission_broker",
            {"capability": cap, "state": st, "scope": new_scope},
            action=f"permission_{st}",
            status="ok",
            approval_state=st,
            summary=f"Permission '{cap}' set to {st} ({new_scope})",
            db_path=db_path,
        )
        return {"ok": True, "capability": cap, **rec}


def check_access(capability: str, db_path: Path = DB_PATH) -> dict[str, Any]:
    cap = (capability or "").strip().lower()
    rec = get_broker_inventory(db_path=db_path)["capabilities"].get(cap)
    if not rec:
        return {"allowed": False, "state": "not_detected", "reason": "Unknown capability"}
    allowed = rec["state"] in ("granted", "connected")
    return {
        "allowed": allowed,
        "state": rec["state"],
        "scope": rec["scope"],
        "purpose": rec.get("purpose", ""),
    }


def list_permission_audit(limit: int = 50, db_path: Path = DB_PATH) -> list[dict[str, Any]]:
    run_migrations(db_path)
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    try:
        rows = conn.execute(
            "SELECT id, ts, capability, action, state, actor, detail FROM permission_audit_logs ORDER BY id DESC LIMIT ?",
            (max(1, min(int(limit), 200)),),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()

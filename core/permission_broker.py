"""core/permission_broker.py — Central Capability Access & Permission Broker for AYAT.

Implements explicit permission state tracking (`unsupported`, `not_detected`,
`not_configured`, `prompt`, `granted`, `denied`, `revoked`, `expired`, `degraded`,
`connected`), location fallback policy, and central revoke/pause controls.
"""
from __future__ import annotations

import os
import platform
import time
from typing import Any

from core.event_bus import publish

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

_GRANTS: dict[str, dict[str, Any]] = {
    "microphone": {"state": "prompt", "scope": "voice_input", "updated_at": ""},
    "camera": {"state": "prompt", "scope": "user_initiated_vision", "updated_at": ""},
    "location": {"state": "not_configured", "scope": "saved_place_only", "updated_at": ""},
    "screen": {"state": "prompt", "scope": "user_initiated_capture", "updated_at": ""},
    "files": {"state": "granted", "scope": "workspace_only", "updated_at": ""},
    "browser": {"state": "granted", "scope": "dedicated_playwright_context", "updated_at": ""},
    "smart_home": {"state": "not_configured", "scope": "ha_rest_local", "updated_at": ""},
    "computer_control": {"state": "prompt", "scope": "approval_gated_actions", "updated_at": ""},
}


def get_broker_inventory() -> dict[str, Any]:
    out = dict(_GRANTS)
    if os.getenv("HA_URL") and os.getenv("HA_TOKEN") and out["smart_home"]["state"] == "not_configured":
        out["smart_home"] = {"state": "connected", "scope": "ha_rest_local", "updated_at": time.strftime("%Y-%m-%dT%H:%M:%S")}
    return {
        "ok": True,
        "platform": platform.system(),
        "valid_states": PERMISSION_STATES,
        "capabilities": out,
    }


def set_permission_state(capability: str, state: str, scope: str = "") -> dict[str, Any]:
    cap = (capability or "").strip().lower()
    st = (state or "").strip().lower()
    if st not in PERMISSION_STATES:
        return {"ok": False, "error": f"Invalid permission state: {st}"}
    cur = _GRANTS.get(cap, {"scope": scope or "default"})
    _GRANTS[cap] = {
        "state": st,
        "scope": scope or cur.get("scope", "default"),
        "updated_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
    }
    publish("ayat.permission.changed", "permission_broker", {"capability": cap, "state": st})
    return {"ok": True, "capability": cap, **_GRANTS[cap]}


def check_access(capability: str) -> dict[str, Any]:
    rec = get_broker_inventory()["capabilities"].get((capability or "").strip().lower())
    if not rec:
        return {"allowed": False, "state": "not_detected", "reason": "Unknown capability"}
    allowed = rec["state"] in ("granted", "connected")
    return {"allowed": allowed, "state": rec["state"], "scope": rec["scope"]}

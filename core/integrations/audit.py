"""Integration audit helpers — event_bus + redacted payloads."""
from __future__ import annotations

from typing import Any

_SECRET_KEYS = (
    "api_key",
    "token",
    "secret",
    "password",
    "authorization",
    "access_token",
    "refresh_token",
    "client_secret",
    "webhook_secret",
)


def redact(payload: dict[str, Any] | None) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for k, v in (payload or {}).items():
        key = str(k).lower()
        if any(s in key for s in _SECRET_KEYS):
            out[k] = "[redacted]"
        elif isinstance(v, dict):
            out[k] = redact(v)
        elif isinstance(v, str) and len(v) > 240:
            out[k] = v[:240] + "…"
        else:
            out[k] = v
    return out


def audit(topic: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    try:
        from core.event_bus import publish

        return publish(topic, "integrations.activepieces", redact(payload))
    except Exception as e:
        return {"topic": topic, "error": str(e)[:160]}


def recent(limit: int = 40) -> list[dict[str, Any]]:
    try:
        from core.event_bus import list_events

        events = list_events(limit=max(1, min(limit, 100)))
        return [
            e
            for e in events
            if str(e.get("topic") or "").startswith("integration.")
            or str(e.get("source") or "") == "integrations.activepieces"
        ]
    except Exception:
        return []

"""Voice pipeline observability helpers."""
from __future__ import annotations

import time
from typing import Any

_RECENT: list[dict[str, Any]] = []
_MAX = 40


def record_voice_event(kind: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    evt = {
        "ts": time.time(),
        "kind": kind,
        "payload": payload or {},
    }
    _RECENT.append(evt)
    if len(_RECENT) > _MAX:
        del _RECENT[:-_MAX]
    try:
        from core.event_bus import publish as publish_event
        publish_event(f"ayat.voice.{kind}", "human_voice", payload or {})
    except Exception:
        pass
    try:
        from core.desktop_services import log_event
        log_event("VOICE", "human_voice", kind.upper(), str((payload or {}).get("summary") or kind)[:180])
    except Exception:
        pass
    return evt


def recent_voice_events(limit: int = 15) -> list[dict[str, Any]]:
    return list(_RECENT[-max(1, min(limit, _MAX)):])

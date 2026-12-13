"""core/event_bus.py — Unified Real-Time Event Bus with SQLite Persistence.

Supports Part L structured events across Brain, Conversation, Voice, Agents,
Tools, MCP, Plugins, Memory, Integrations, Automation, Computer Control,
and Desktop/Web UI while staying backwards-compatible with `publish(topic, source, payload)`.
"""
from __future__ import annotations

import json
import sqlite3
import threading
import time
import uuid
from pathlib import Path
from typing import Any, Callable

from core.desktop_services import redact_secrets
from core.migrations import DB_PATH, run_migrations

_LOCK = threading.RLock()
_SUBSCRIBERS: list[Callable[[dict[str, Any]], None]] = []
_RING: list[dict[str, Any]] = []
_RING_MAX = 250


def subscribe(handler: Callable[[dict[str, Any]], None]) -> None:
    with _LOCK:
        if handler not in _SUBSCRIBERS:
            _SUBSCRIBERS.append(handler)


def unsubscribe(handler: Callable[[dict[str, Any]], None]) -> None:
    with _LOCK:
        if handler in _SUBSCRIBERS:
            _SUBSCRIBERS.remove(handler)


def _safe_str(val: Any, limit: int = 300) -> str:
    if val is None:
        return ""
    return redact_secrets(str(val))[:limit]


def _ensure_conn(db_path: Path = DB_PATH) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path))
    try:
        conn.execute("SELECT 1 FROM unified_events LIMIT 1")
        return conn
    except sqlite3.OperationalError:
        conn.close()
        run_migrations(db_path)
        return sqlite3.connect(str(db_path))


def publish(
    topic: str,
    source: str,
    payload: dict[str, Any] | None = None,
    *,
    task_id: str = "",
    conversation_id: str = "",
    action: str = "",
    status: str = "",
    duration_ms: float = 0.0,
    provider: str = "",
    error: str = "",
    approval_state: str = "",
    summary: str = "",
    db_path: Path = DB_PATH,
) -> dict[str, Any]:
    """Publish a structured event to SQLite (`system_events` + `unified_events`) and live subscribers."""
    raw_payload = dict(payload or {})
    ts = time.strftime("%Y-%m-%dT%H:%M:%S")
    event_id = f"evt_{uuid.uuid4().hex[:12]}"

    inferred_action = action or str(raw_payload.get("action") or topic.split(".")[-1] or topic)
    inferred_status = status or str(raw_payload.get("status") or ("error" if (error or raw_payload.get("error")) else "ok"))
    inferred_provider = provider or str(raw_payload.get("provider") or "")
    inferred_task = task_id or str(raw_payload.get("task_id") or raw_payload.get("runtime_task_id") or "")
    inferred_conv = conversation_id or str(raw_payload.get("conversation_id") or "")
    inferred_approval = approval_state or str(raw_payload.get("approval_state") or "none")
    inferred_error = _safe_str(error or raw_payload.get("error") or "", 400)
    inferred_duration = float(duration_ms or raw_payload.get("duration_ms") or raw_payload.get("ms") or 0.0)
    inferred_summary = _safe_str(
        summary or raw_payload.get("summary") or f"{source}: {inferred_action} ({inferred_status})",
        280,
    )

    safe_payload_str = redact_secrets(json.dumps(raw_payload, default=str))[:2000]
    try:
        safe_payload = json.loads(safe_payload_str)
    except Exception:
        safe_payload = {"raw": safe_payload_str[:400]}

    event: dict[str, Any] = {
        "event_id": event_id,
        "ts": ts,
        "topic": topic,
        "source": source,
        "component": source,
        "action": inferred_action,
        "status": inferred_status,
        "duration_ms": round(inferred_duration, 2),
        "provider": inferred_provider,
        "task_id": inferred_task,
        "conversation_id": inferred_conv,
        "approval_state": inferred_approval,
        "error": inferred_error,
        "summary": inferred_summary,
        "payload": safe_payload,
    }

    with _LOCK:
        _RING.append(event)
        if len(_RING) > _RING_MAX:
            del _RING[:-_RING_MAX]

        try:
            conn = _ensure_conn(db_path)
            try:
                conn.execute(
                    "INSERT INTO system_events (ts, topic, source, payload_json) VALUES (?,?,?,?)",
                    (ts, topic, source, safe_payload_str[:1000]),
                )
                conn.execute(
                    """
                    INSERT INTO unified_events (
                        event_id, ts, topic, component, action, status, duration_ms,
                        provider, task_id, conversation_id, approval_state, error, summary, payload_json
                    ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                    """,
                    (
                        event_id, ts, topic, source, inferred_action, inferred_status,
                        round(inferred_duration, 2), inferred_provider, inferred_task,
                        inferred_conv, inferred_approval, inferred_error, inferred_summary,
                        safe_payload_str,
                    ),
                )
                conn.commit()
            finally:
                conn.close()
        except Exception:
            pass

        subscribers = list(_SUBSCRIBERS)

    for fn in subscribers:
        try:
            fn(event)
        except Exception:
            pass
    return event


def list_events(
    limit: int = 40,
    topic: str = "",
    *,
    component: str = "",
    status: str = "",
    task_id: str = "",
    db_path: Path = DB_PATH,
) -> list[dict[str, Any]]:
    """Return recent structured events from SQLite with optional filters."""
    run_migrations(db_path)
    capped = max(1, min(int(limit), 200))
    clauses: list[str] = []
    params: list[Any] = []
    if topic:
        clauses.append("topic = ?")
        params.append(topic)
    if component:
        clauses.append("component = ?")
        params.append(component)
    if status:
        clauses.append("status = ?")
        params.append(status)
    if task_id:
        clauses.append("task_id = ?")
        params.append(task_id)

    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    try:
        rows = conn.execute(
            f"""
            SELECT id, event_id, ts, topic, component, action, status, duration_ms,
                   provider, task_id, conversation_id, approval_state, error, summary, payload_json
            FROM unified_events
            {where}
            ORDER BY id DESC
            LIMIT ?
            """,
            (*params, capped),
        ).fetchall()
        if rows:
            out: list[dict[str, Any]] = []
            for r in rows:
                try:
                    payload = json.loads(r["payload_json"] or "{}")
                except Exception:
                    payload = {}
                out.append(
                    {
                        "id": r["id"],
                        "event_id": r["event_id"],
                        "ts": r["ts"],
                        "topic": r["topic"],
                        "source": r["component"],
                        "component": r["component"],
                        "action": r["action"],
                        "status": r["status"],
                        "duration_ms": r["duration_ms"],
                        "provider": r["provider"],
                        "task_id": r["task_id"],
                        "conversation_id": r["conversation_id"],
                        "approval_state": r["approval_state"],
                        "error": r["error"],
                        "summary": r["summary"],
                        "payload": payload,
                    }
                )
            return out

        # Fallback for pre-migration legacy rows in system_events
        if topic:
            legacy = conn.execute(
                "SELECT id, ts, topic, source, payload_json FROM system_events WHERE topic=? ORDER BY id DESC LIMIT ?",
                (topic, capped),
            ).fetchall()
        else:
            legacy = conn.execute(
                "SELECT id, ts, topic, source, payload_json FROM system_events ORDER BY id DESC LIMIT ?",
                (capped,),
            ).fetchall()
        return [
            {
                "id": r["id"],
                "event_id": f"legacy_{r['id']}",
                "ts": r["ts"],
                "topic": r["topic"],
                "source": r["source"],
                "component": r["source"],
                "action": r["topic"].split(".")[-1],
                "status": "ok",
                "duration_ms": 0.0,
                "provider": "",
                "task_id": "",
                "conversation_id": "",
                "approval_state": "none",
                "error": "",
                "summary": f"{r['source']}: {r['topic']}",
                "payload": json.loads(r["payload_json"] or "{}"),
            }
            for r in legacy
        ]
    finally:
        conn.close()


def recent_ring_events(limit: int = 50) -> list[dict[str, Any]]:
    with _LOCK:
        return list(reversed(_RING[-max(1, min(int(limit), _RING_MAX)):]))

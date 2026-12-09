"""core/event_bus.py — Unified Internal Event Bus with SQLite Persistence."""
from __future__ import annotations

import json
import sqlite3
import time
from typing import Any, Callable

from core.migrations import DB_PATH, run_migrations

_SUBSCRIBERS: list[Callable[[dict[str, Any]], None]] = []


def subscribe(handler: Callable[[dict[str, Any]], None]) -> None:
    if handler not in _SUBSCRIBERS:
        _SUBSCRIBERS.append(handler)


def publish(topic: str, source: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    event = {
        "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "topic": topic,
        "source": source,
        "payload": payload or {},
    }
    try:
        conn = sqlite3.connect(str(DB_PATH))
        conn.execute(
            "INSERT INTO system_events (ts, topic, source, payload_json) VALUES (?,?,?,?)",
            (event["ts"], topic, source, json.dumps(event["payload"])[:1000]),
        )
        conn.commit()
        conn.close()
    except sqlite3.OperationalError:
        run_migrations(DB_PATH)
        conn = sqlite3.connect(str(DB_PATH))
        conn.execute(
            "INSERT INTO system_events (ts, topic, source, payload_json) VALUES (?,?,?,?)",
            (event["ts"], topic, source, json.dumps(event["payload"])[:1000]),
        )
        conn.commit()
        conn.close()

    for fn in list(_SUBSCRIBERS):
        try:
            fn(event)
        except Exception:
            pass
    return event


def list_events(limit: int = 40, topic: str = "") -> list[dict[str, Any]]:
    run_migrations(DB_PATH)
    conn = sqlite3.connect(str(DB_PATH))
    if topic:
        rows = conn.execute(
            "SELECT id, ts, topic, source, payload_json FROM system_events WHERE topic=? ORDER BY id DESC LIMIT ?",
            (topic, max(1, min(limit, 200))),
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT id, ts, topic, source, payload_json FROM system_events ORDER BY id DESC LIMIT ?",
            (max(1, min(limit, 200)),),
        ).fetchall()
    conn.close()
    return [
        {"id": r[0], "ts": r[1], "topic": r[2], "source": r[3], "payload": json.loads(r[4] or "{}")}
        for r in rows
    ]

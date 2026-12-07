"""core/ayat_store.py — Unified SQLite Persistence Store for AYAT OS.

Manages persistent conversations, messages, notifications, MCP servers,
automations, workspace layouts, and database backups in memory/ayat_os.db.
Created by Tarik Islam.
"""
from __future__ import annotations

import json
import shutil
import sqlite3
import time
import uuid
from pathlib import Path
from typing import Any

from gui.theme import BASE_DIR

DB_PATH = BASE_DIR / "memory" / "ayat_os.db"
BACKUP_DIR = BASE_DIR / "memory" / "backups"

_DEFAULT_MCP_SERVERS = [
    {
        "id": "mcp_ayat_core",
        "name": "AYAT Core Tools",
        "transport": "internal",
        "endpoint": "builtin://actions",
        "command": "core.action_loader",
        "enabled": 1,
        "status": "ACTIVE",
        "tools_json": json.dumps(["open_app", "web_search", "weather_report", "system_monitor", "file_controller", "islamic_knowledge"]),
    },
    {
        "id": "mcp_filesystem",
        "name": "Workspace Filesystem",
        "transport": "stdio",
        "endpoint": str(BASE_DIR),
        "command": "npx -y @modelcontextprotocol/server-filesystem",
        "enabled": 1,
        "status": "READY",
        "tools_json": json.dumps(["read_file", "list_directory", "search_files"]),
    },
    {
        "id": "mcp_github_discovery",
        "name": "GitHub & HF Discovery",
        "transport": "http",
        "endpoint": "https://api.github.com",
        "command": "core.capability_discovery",
        "enabled": 1,
        "status": "READY",
        "tools_json": json.dumps(["search_github", "search_huggingface", "search_pypi", "search_npm"]),
    },
]


def get_conn(db_path: Path = DB_PATH) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    conn.execute("""
        CREATE TABLE IF NOT EXISTS conversations (
            id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            language TEXT NOT NULL DEFAULT 'Hinglish',
            summary TEXT NOT NULL DEFAULT '',
            created_at REAL NOT NULL,
            updated_at REAL NOT NULL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS messages (
            id TEXT PRIMARY KEY,
            conversation_id TEXT NOT NULL,
            role TEXT NOT NULL,
            content TEXT NOT NULL,
            emotion TEXT NOT NULL DEFAULT 'calm',
            language TEXT NOT NULL DEFAULT 'Hinglish',
            voice_engine TEXT NOT NULL DEFAULT '',
            model_used TEXT NOT NULL DEFAULT '',
            latency_ms REAL NOT NULL DEFAULT 0.0,
            created_at REAL NOT NULL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS notifications (
            id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            body TEXT NOT NULL,
            severity TEXT NOT NULL DEFAULT 'INFO',
            source TEXT NOT NULL DEFAULT 'AYAT',
            is_read INTEGER NOT NULL DEFAULT 0,
            created_at REAL NOT NULL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS mcp_servers (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            transport TEXT NOT NULL,
            endpoint TEXT NOT NULL,
            command TEXT NOT NULL,
            enabled INTEGER NOT NULL DEFAULT 1,
            status TEXT NOT NULL DEFAULT 'READY',
            tools_json TEXT NOT NULL DEFAULT '[]',
            created_at REAL NOT NULL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS automations (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            trigger_type TEXT NOT NULL,
            schedule_or_event TEXT NOT NULL,
            action_json TEXT NOT NULL,
            enabled INTEGER NOT NULL DEFAULT 1,
            last_run REAL NOT NULL DEFAULT 0.0,
            created_at REAL NOT NULL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS workspace_layouts (
            workspace_id TEXT PRIMARY KEY,
            layout_json TEXT NOT NULL,
            updated_at REAL NOT NULL
        )
    """)
    # Seed default MCP servers once if empty
    cnt = conn.execute("SELECT COUNT(*) FROM mcp_servers").fetchone()[0]
    if cnt == 0:
        now = time.time()
        for srv in _DEFAULT_MCP_SERVERS:
            conn.execute(
                "INSERT INTO mcp_servers (id, name, transport, endpoint, command, enabled, status, tools_json, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (srv["id"], srv["name"], srv["transport"], srv["endpoint"], srv["command"], srv["enabled"], srv["status"], srv["tools_json"], now),
            )
    conn.commit()
    return conn


# ── Conversations & Messages ─────────────────────────────────────────────────

def create_conversation(title: str = "New Conversation", language: str = "Hinglish", db_path: Path = DB_PATH) -> dict[str, Any]:
    cid = f"conv_{uuid.uuid4().hex[:10]}"
    now = time.time()
    conn = get_conn(db_path)
    try:
        conn.execute(
            "INSERT INTO conversations (id, title, language, summary, created_at, updated_at) VALUES (?, ?, ?, '', ?, ?)",
            (cid, title.strip() or "New Conversation", language, now, now),
        )
        conn.commit()
        return {"id": cid, "title": title, "language": language, "summary": "", "created_at": now, "updated_at": now}
    finally:
        conn.close()


def list_conversations(query: str = "", limit: int = 30, db_path: Path = DB_PATH) -> list[dict[str, Any]]:
    conn = get_conn(db_path)
    try:
        if query.strip():
            like = f"%{query.strip()}%"
            rows = conn.execute(
                """
                SELECT DISTINCT c.id, c.title, c.language, c.summary, c.created_at, c.updated_at
                FROM conversations c
                LEFT JOIN messages m ON m.conversation_id = c.id
                WHERE c.title LIKE ? OR c.summary LIKE ? OR m.content LIKE ?
                ORDER BY c.updated_at DESC LIMIT ?
                """,
                (like, like, like, limit),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT id, title, language, summary, created_at, updated_at FROM conversations ORDER BY updated_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def add_message(
    conversation_id: str,
    role: str,
    content: str,
    *,
    emotion: str = "calm",
    language: str = "Hinglish",
    voice_engine: str = "",
    model_used: str = "",
    latency_ms: float = 0.0,
    db_path: Path = DB_PATH,
) -> dict[str, Any]:
    mid = f"msg_{uuid.uuid4().hex[:10]}"
    now = time.time()
    conn = get_conn(db_path)
    try:
        exists = conn.execute("SELECT id, title FROM conversations WHERE id = ?", (conversation_id,)).fetchone()
        if not exists:
            conn.execute(
                "INSERT INTO conversations (id, title, language, summary, created_at, updated_at) VALUES (?, ?, ?, '', ?, ?)",
                (conversation_id, content[:48].strip() or "Conversation", language, now, now),
            )
        elif exists["title"] == "New Conversation" and role == "user" and content.strip():
            conn.execute("UPDATE conversations SET title = ?, updated_at = ? WHERE id = ?", (content[:48].strip(), now, conversation_id))
        else:
            conn.execute("UPDATE conversations SET updated_at = ?, language = ? WHERE id = ?", (now, language, conversation_id))

        conn.execute(
            """
            INSERT INTO messages (id, conversation_id, role, content, emotion, language, voice_engine, model_used, latency_ms, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (mid, conversation_id, role, content, emotion, language, voice_engine, model_used, round(float(latency_ms), 2), now),
        )
        conn.commit()
        return {
            "id": mid,
            "conversation_id": conversation_id,
            "role": role,
            "content": content,
            "emotion": emotion,
            "language": language,
            "voice_engine": voice_engine,
            "model_used": model_used,
            "latency_ms": latency_ms,
            "created_at": now,
        }
    finally:
        conn.close()


def get_messages(conversation_id: str, limit: int = 100, db_path: Path = DB_PATH) -> list[dict[str, Any]]:
    conn = get_conn(db_path)
    try:
        rows = conn.execute(
            "SELECT * FROM messages WHERE conversation_id = ? ORDER BY created_at ASC LIMIT ?",
            (conversation_id, limit),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def delete_conversation(conversation_id: str, db_path: Path = DB_PATH) -> bool:
    conn = get_conn(db_path)
    try:
        conn.execute("DELETE FROM messages WHERE conversation_id = ?", (conversation_id,))
        cur = conn.execute("DELETE FROM conversations WHERE id = ?", (conversation_id,))
        conn.commit()
        return cur.rowcount > 0
    finally:
        conn.close()


# ── Notifications ─────────────────────────────────────────────────────────────

def push_notification(title: str, body: str, severity: str = "INFO", source: str = "AYAT", db_path: Path = DB_PATH) -> dict[str, Any]:
    nid = f"ntf_{uuid.uuid4().hex[:10]}"
    now = time.time()
    conn = get_conn(db_path)
    try:
        conn.execute(
            "INSERT INTO notifications (id, title, body, severity, source, is_read, created_at) VALUES (?, ?, ?, ?, ?, 0, ?)",
            (nid, title, body, severity.upper(), source, now),
        )
        conn.commit()
        return {"id": nid, "title": title, "body": body, "severity": severity.upper(), "source": source, "is_read": 0, "created_at": now}
    finally:
        conn.close()


def list_notifications(limit: int = 30, db_path: Path = DB_PATH) -> list[dict[str, Any]]:
    conn = get_conn(db_path)
    try:
        rows = conn.execute("SELECT * FROM notifications ORDER BY created_at DESC LIMIT ?", (limit,)).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def mark_notifications_read(notification_id: str = "", db_path: Path = DB_PATH) -> int:
    conn = get_conn(db_path)
    try:
        if notification_id:
            cur = conn.execute("UPDATE notifications SET is_read = 1 WHERE id = ?", (notification_id,))
        else:
            cur = conn.execute("UPDATE notifications SET is_read = 1")
        conn.commit()
        return cur.rowcount
    finally:
        conn.close()


# ── MCP Servers ───────────────────────────────────────────────────────────────

def list_mcp_servers(db_path: Path = DB_PATH) -> list[dict[str, Any]]:
    conn = get_conn(db_path)
    try:
        rows = conn.execute("SELECT * FROM mcp_servers ORDER BY created_at ASC").fetchall()
        out = []
        for r in rows:
            d = dict(r)
            try:
                d["tools"] = json.loads(d.pop("tools_json", "[]"))
            except Exception:
                d["tools"] = []
            d["enabled"] = bool(d["enabled"])
            out.append(d)
        return out
    finally:
        conn.close()


def register_mcp_server(name: str, transport: str, endpoint: str, command: str = "", tools: list[str] | None = None, db_path: Path = DB_PATH) -> dict[str, Any]:
    sid = f"mcp_{uuid.uuid4().hex[:8]}"
    now = time.time()
    conn = get_conn(db_path)
    try:
        conn.execute(
            "INSERT INTO mcp_servers (id, name, transport, endpoint, command, enabled, status, tools_json, created_at) VALUES (?, ?, ?, ?, ?, 1, 'REGISTERED', ?, ?)",
            (sid, name.strip(), transport.strip(), endpoint.strip(), command.strip(), json.dumps(tools or []), now),
        )
        conn.commit()
        return {"id": sid, "name": name, "transport": transport, "endpoint": endpoint, "enabled": True, "status": "REGISTERED", "tools": tools or []}
    finally:
        conn.close()


def toggle_mcp_server(server_id: str, enabled: bool, db_path: Path = DB_PATH) -> dict[str, Any]:
    conn = get_conn(db_path)
    try:
        cur = conn.execute(
            "UPDATE mcp_servers SET enabled = ?, status = ? WHERE id = ?",
            (1 if enabled else 0, "ACTIVE" if enabled else "DISABLED", server_id),
        )
        conn.commit()
        return {"ok": cur.rowcount > 0, "id": server_id, "enabled": enabled}
    finally:
        conn.close()


# ── Automations ───────────────────────────────────────────────────────────────

def list_automations(db_path: Path = DB_PATH) -> list[dict[str, Any]]:
    conn = get_conn(db_path)
    try:
        rows = conn.execute("SELECT * FROM automations ORDER BY created_at DESC").fetchall()
        out = []
        for r in rows:
            d = dict(r)
            try:
                d["action"] = json.loads(d.pop("action_json", "{}"))
            except Exception:
                d["action"] = {}
            d["enabled"] = bool(d["enabled"])
            out.append(d)
        return out
    finally:
        conn.close()


def create_automation(name: str, trigger_type: str, schedule_or_event: str, action: dict[str, Any], db_path: Path = DB_PATH) -> dict[str, Any]:
    aid = f"auto_{uuid.uuid4().hex[:8]}"
    now = time.time()
    conn = get_conn(db_path)
    try:
        conn.execute(
            "INSERT INTO automations (id, name, trigger_type, schedule_or_event, action_json, enabled, last_run, created_at) VALUES (?, ?, ?, ?, ?, 1, 0.0, ?)",
            (aid, name.strip(), trigger_type.strip(), schedule_or_event.strip(), json.dumps(action), now),
        )
        conn.commit()
        return {"id": aid, "name": name, "trigger_type": trigger_type, "schedule_or_event": schedule_or_event, "action": action, "enabled": True}
    finally:
        conn.close()


def mark_automation_run(automation_id: str, db_path: Path = DB_PATH) -> None:
    conn = get_conn(db_path)
    try:
        conn.execute("UPDATE automations SET last_run = ? WHERE id = ?", (time.time(), automation_id))
        conn.commit()
    finally:
        conn.close()


# ── Backups ───────────────────────────────────────────────────────────────────

def create_backup(db_path: Path = DB_PATH, backup_dir: Path = BACKUP_DIR) -> dict[str, Any]:
    backup_dir.mkdir(parents=True, exist_ok=True)
    get_conn(db_path).close()
    ts = time.strftime("%Y%m%d_%H%M%S")
    dest = backup_dir / f"ayat_os_{ts}.db"
    shutil.copy2(db_path, dest)
    return {"ok": True, "file": dest.name, "size_kb": round(dest.stat().st_size / 1024.0, 2)}


def list_backups(backup_dir: Path = BACKUP_DIR) -> list[dict[str, Any]]:
    if not backup_dir.exists():
        return []
    files = sorted(backup_dir.glob("ayat_os_*.db"), reverse=True)
    return [{"file": f.name, "size_kb": round(f.stat().st_size / 1024.0, 2), "mtime": f.stat().st_mtime} for f in files[:20]]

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

from core.paths import data_dir

BASE_DIR = data_dir()
DB_PATH = BASE_DIR / "memory" / "ayat_os.db"
BACKUP_DIR = BASE_DIR / "memory" / "backups"

# Seeded rows are REGISTERED only. CONNECTED/ACTIVE require a real MCP health check
# (not yet implemented). Internal action bridges are labeled honestly as INTERNAL.
_DEFAULT_MCP_SERVERS = [
    {
        "id": "mcp_ayat_core",
        "name": "AYAT Core Tools (internal actions)",
        "transport": "internal",
        "endpoint": "builtin://actions",
        "command": "core.action_loader",
        "enabled": 1,
        "status": "INTERNAL",
        "tools_json": json.dumps(["open_app", "web_search", "weather_report", "system_monitor", "file_controller", "islamic_knowledge"]),
    },
    {
        "id": "mcp_filesystem",
        "name": "Workspace Filesystem",
        "transport": "stdio",
        "endpoint": str(BASE_DIR),
        "command": "npx -y @modelcontextprotocol/server-filesystem",
        "enabled": 0,
        "status": "REGISTERED",
        "tools_json": json.dumps(["read_file", "list_directory", "search_files"]),
    },
    {
        "id": "mcp_github_discovery",
        "name": "GitHub & HF Discovery",
        "transport": "http",
        "endpoint": "https://api.github.com",
        "command": "core.capability_discovery",
        "enabled": 1,
        "status": "REGISTERED",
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
            status TEXT NOT NULL DEFAULT 'REGISTERED',
            tools_json TEXT NOT NULL DEFAULT '[]',
            created_at REAL NOT NULL
        )
    """)
    # Existing DBs may still carry the old READY default / rows; normalize on open.
    try:
        conn.execute(
            """
            UPDATE mcp_servers
            SET status = CASE
                WHEN transport = 'internal' THEN 'INTERNAL'
                WHEN enabled = 0 THEN 'DISABLED'
                WHEN status IN ('ACTIVE', 'READY', 'CONNECTED') THEN 'REGISTERED'
                ELSE status
            END
            """
        )
        conn.commit()
    except Exception:
        pass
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
    """Enable/disable a registered server. Enabling never implies CONNECTED."""
    conn = get_conn(db_path)
    try:
        row = conn.execute("SELECT transport, status FROM mcp_servers WHERE id = ?", (server_id,)).fetchone()
        if row is None:
            return {"ok": False, "id": server_id, "enabled": enabled, "error": "Server not found"}
        transport = str(row["transport"] or "")
        if not enabled:
            status = "DISABLED"
        elif transport == "internal":
            status = "INTERNAL"
        else:
            # Honest: toggled on, but protocol health is not proven yet.
            status = "REGISTERED"
        cur = conn.execute(
            "UPDATE mcp_servers SET enabled = ?, status = ? WHERE id = ?",
            (1 if enabled else 0, status, server_id),
        )
        conn.commit()
        return {"ok": cur.rowcount > 0, "id": server_id, "enabled": enabled, "status": status}
    finally:
        conn.close()


def normalize_mcp_statuses(db_path: Path = DB_PATH) -> int:
    """Rewrite legacy over-claimed ACTIVE/READY/CONNECTED labels to REGISTERED/INTERNAL."""
    conn = get_conn(db_path)
    try:
        cur = conn.execute(
            """
            UPDATE mcp_servers
            SET status = CASE
                WHEN transport = 'internal' THEN 'INTERNAL'
                WHEN enabled = 0 THEN 'DISABLED'
                WHEN status IN ('ACTIVE', 'READY', 'CONNECTED') THEN 'REGISTERED'
                ELSE status
            END
            """
        )
        conn.commit()
        return cur.rowcount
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


def get_automation(automation_id: str, db_path: Path = DB_PATH) -> dict[str, Any] | None:
    conn = get_conn(db_path)
    try:
        row = conn.execute("SELECT * FROM automations WHERE id = ?", (automation_id,)).fetchone()
        if row is None:
            return None
        d = dict(row)
        try:
            d["action"] = json.loads(d.pop("action_json", "{}"))
        except Exception:
            d["action"] = {}
        d["enabled"] = bool(d["enabled"])
        return d
    finally:
        conn.close()


def run_automation(automation_id: str, db_path: Path = DB_PATH) -> dict[str, Any]:
    """Execute the configured action for one automation. Never report success without doing the work."""
    auto = get_automation(automation_id, db_path=db_path)
    if auto is None:
        return {"ok": False, "id": automation_id, "status": "NOT_FOUND", "error": "Automation not found"}
    if not auto.get("enabled", True):
        return {"ok": False, "id": automation_id, "status": "DISABLED", "error": "Automation is disabled"}

    action = auto.get("action") or {}
    # Persisted automation payloads may be edited outside this API or left by
    # older versions. Reject malformed JSON shapes instead of crashing.
    if not isinstance(action, dict):
        return {
            "ok": False,
            "id": automation_id,
            "status": "INVALID_ACTION",
            "error": "Automation action must be a JSON object",
        }
    action_type = str(action.get("type") or "notify").strip().lower()
    result: dict[str, Any] = {"action_type": action_type}

    try:
        if action_type in ("notify", "notification"):
            message = str(action.get("message") or f"Automation {auto.get('name')} triggered")
            push_notification(
                str(auto.get("name") or "Automation"),
                message,
                "INFO",
                "LOOP",
                db_path=db_path,
            )
            result["executed"] = "notification"
        elif action_type in ("obsidian", "vault_note"):
            from core.orin_control_plane import sync_obsidian_vault
            title = str(action.get("title") or auto.get("name") or "Automation_Note")
            content = str(action.get("content") or action.get("message") or f"Triggered {automation_id}")
            result["vault"] = sync_obsidian_vault(title, content)
            result["executed"] = "obsidian"
        elif action_type in ("orin_task", "task"):
            from core.orin_control_plane import create_task, dispatch_to_task_engine
            title = str(action.get("title") or action.get("task") or auto.get("name") or "Automation task")
            agent_id = str(action.get("agent_id") or "LOOP")
            task_action = str(action.get("action") or "plan")
            # Never auto-approve sensitive work from an automation payload.
            task = create_task(title, agent_id=agent_id, action=task_action, approved=False, db_path=db_path)
            result["task"] = task
            if task.get("status") == "QUEUED" and (task.get("auth") or {}).get("allowed"):
                dispatch = dispatch_to_task_engine(task, db_path=db_path)
                result["dispatch"] = dispatch
                result["executed"] = "orin_task_dispatched"
                if not dispatch.get("runtime_task_id"):
                    mark_automation_run(automation_id, db_path=db_path)
                    return {
                        "ok": False,
                        "id": automation_id,
                        "status": "DISPATCH_FAILED",
                        "name": auto.get("name"),
                        **result,
                    }
            else:
                result["dispatch"] = "awaiting_approval"
                result["executed"] = "orin_task_created"
                mark_automation_run(automation_id, db_path=db_path)
                return {
                    "ok": True,
                    "id": automation_id,
                    "status": "TASK_AWAITING_APPROVAL",
                    "name": auto.get("name"),
                    **result,
                }
        else:
            return {
                "ok": False,
                "id": automation_id,
                "status": "UNSUPPORTED_ACTION",
                "error": f"Action type '{action_type}' is not executable yet",
                "action": action,
            }
    except Exception as exc:
        return {
            "ok": False,
            "id": automation_id,
            "status": "FAILED",
            "error": f"{type(exc).__name__}: {exc}",
            "action": action,
        }

    mark_automation_run(automation_id, db_path=db_path)
    return {"ok": True, "id": automation_id, "status": "COMPLETED", "name": auto.get("name"), **result}


# ── Backups ───────────────────────────────────────────────────────────────────

def create_backup(db_path: Path = DB_PATH, backup_dir: Path = BACKUP_DIR) -> dict[str, Any]:
    backup_dir.mkdir(parents=True, exist_ok=True)
    get_conn(db_path).close()
    ts = time.strftime("%Y%m%d_%H%M%S")
    dest = backup_dir / f"ayat_os_{ts}.db"
    shutil.copy2(db_path, dest)
    val = validate_backup(dest)
    return {
        "ok": bool(val.get("ok")),
        "file": dest.name,
        "size_kb": round(dest.stat().st_size / 1024.0, 2),
        "integrity": val.get("integrity"),
        "sha256": val.get("sha256"),
    }


def list_backups(backup_dir: Path = BACKUP_DIR) -> list[dict[str, Any]]:
    if not backup_dir.exists():
        return []
    files = sorted(backup_dir.glob("ayat_os_*.db"), reverse=True)
    return [{"file": f.name, "size_kb": round(f.stat().st_size / 1024.0, 2), "mtime": f.stat().st_mtime} for f in files[:20]]


def validate_backup(backup_file: Path) -> dict[str, Any]:
    """Run SQLite PRAGMA integrity_check and compute SHA-256 on a backup file."""
    import hashlib
    p = Path(backup_file)
    if not p.is_file():
        return {"ok": False, "integrity": "FILE_NOT_FOUND", "sha256": ""}
    conn = None
    try:
        conn = sqlite3.connect(str(p))
        row = conn.execute("PRAGMA integrity_check").fetchone()
        tables = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
        ok = bool(row and str(row[0]).lower() == "ok" and len(tables) > 0)
        digest = hashlib.sha256(p.read_bytes()).hexdigest()[:16]
        return {"ok": ok, "integrity": str(row[0] if row else "unknown"), "tables": len(tables), "sha256": digest}
    except Exception as exc:
        return {"ok": False, "integrity": f"ERROR: {exc}", "sha256": ""}
    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass


def restore_backup(
    backup_file: str | Path,
    *,
    db_path: Path = DB_PATH,
    backup_dir: Path = BACKUP_DIR,
) -> dict[str, Any]:
    """Validate backup integrity, save a pre-restore rollback copy, and restore safely."""
    p = Path(backup_file)
    if not p.is_absolute():
        p = (backup_dir / Path(backup_file).name).resolve()
        if not p.is_relative_to(backup_dir.resolve()):
            return {"ok": False, "error": "Invalid backup path"}
    val = validate_backup(p)
    if not val.get("ok"):
        return {"ok": False, "status": "CORRUPT_BACKUP", "validation": val}

    pre_bak = db_path.with_suffix(".pre_restore.bak")
    if db_path.is_file():
        shutil.copy2(db_path, pre_bak)
    try:
        from core.migrations import run_migrations
        db_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, db_path)
        run_migrations(db_path)
        post = validate_backup(db_path)
        if not post.get("ok"):
            if pre_bak.is_file():
                shutil.copy2(pre_bak, db_path)
            return {"ok": False, "status": "POST_RESTORE_FAILED", "validation": post}
        return {"ok": True, "status": "RESTORED", "file": p.name, "validation": post, "rollback_bak": pre_bak.name}
    except Exception as exc:
        if pre_bak.is_file():
            shutil.copy2(pre_bak, db_path)
        return {"ok": False, "status": "RESTORE_ERROR", "error": str(exc)}


def prune_backups(*, keep: int = 10, backup_dir: Path = BACKUP_DIR) -> dict[str, Any]:
    if not backup_dir.exists():
        return {"ok": True, "removed": []}
    files = sorted(backup_dir.glob("ayat_os_*.db"), reverse=True)
    removed: list[str] = []
    for old in files[max(1, keep):]:
        try:
            old.unlink()
            removed.append(old.name)
        except OSError:
            continue
    return {"ok": True, "kept": min(len(files), max(1, keep)), "removed": removed}

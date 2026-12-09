"""core/orin_control_plane.py — AYAT Local AI Control Plane (ORIN + 6 Specialist Agents).

Coordinates:
- ORIN (Primary Coordinator: planning, delegation, verification)
- NOVA (Research: web, GitHub, docs, knowledge extraction)
- VESK (Execution: browser, desktop, files, terminal, code)
- LUMA (Vision: camera, screenshots, OCR, visual context)
- KIRA (Personal AI: conversation, voice, user memory, reminders)
- DASH (Monitoring: system status, task reports, errors, audit logs)
- LOOP (Automation: schedules, event triggers, recurring tasks, recovery)

Backed by SQLite (memory/ayat_os.db) with a 4-level autonomy policy (0 Observe,
1 Routine, 2 Controlled, 3 Sensitive requiring explicit approval) and 3 network modes.
Created by Tarik Islam.
"""
from __future__ import annotations

import json
import sqlite3
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from core.paths import data_dir

BASE_DIR = data_dir()
DB_PATH = BASE_DIR / "memory" / "ayat_os.db"

# Specialist agents are control-plane metadata. TaskEngine profiles live in
# agents/*.md — map honestly; never invent workers that are not on disk.
_AGENT_TO_PROFILE = {
    "NOVA": "researcher",
    "ORIN": "general",
    "VESK": "executor",
    "LUMA": "general",
    "KIRA": "companion",
    "DASH": "monitor",
    "LOOP": "general",
}

_PROFILE_NOTES = {
    "NOVA": "NOVA mapped to TaskEngine researcher profile",
    "ORIN": "ORIN uses TaskEngine general profile",
    "VESK": "VESK mapped to TaskEngine executor profile (desktop/file-oriented instructions)",
    "LUMA": "LUMA has no vision-specialist TaskEngine profile yet; using general",
    "KIRA": "KIRA mapped to TaskEngine companion profile",
    "DASH": "DASH mapped to TaskEngine monitor profile",
    "LOOP": "LOOP has no automation-specialist TaskEngine profile yet; using general",
}


def task_engine_profile_for(agent_id: str) -> tuple[str, str]:
    """Return (profile_name, honesty_note)."""
    aid = (agent_id or "ORIN").strip().upper() or "ORIN"
    profile = _AGENT_TO_PROFILE.get(aid, "general")
    note = _PROFILE_NOTES.get(aid) or f"Using TaskEngine profile '{profile}'"
    return profile, note


def list_specialist_profile_map() -> list[dict[str, str]]:
    """Dashboard/API view of ORIN agent → TaskEngine profile mapping."""
    out = []
    for agent, profile in _AGENT_TO_PROFILE.items():
        out.append(
            {
                "agent_id": agent,
                "task_engine_profile": profile,
                "note": _PROFILE_NOTES.get(agent, ""),
            }
        )
    return out


def dispatch_to_task_engine(task_record: dict[str, Any], db_path: Path = DB_PATH) -> dict[str, Any]:
    """Run an authorized ORIN task through AYAT's singleton TaskEngine."""
    from core.tasks.desktop import ensure

    agent_id = str(task_record.get("agent_id") or "ORIN")
    profile, note = task_engine_profile_for(agent_id)
    try:
        runtime = ensure().start(
            task=str(task_record.get("title") or "").strip(),
            agent=profile,
            deliver="panel",
            origin="dashboard",
            title=str(task_record.get("title") or "ORIN task"),
            extra={
                "orin_task_id": task_record.get("id"),
                "orin_agent_id": agent_id,
                "profile_note": note,
            },
        )
        record_task_runtime(
            task_record["id"],
            runtime["id"],
            runtime.get("status", "queued"),
            db_path=db_path,
        )
        return {
            "runtime_task_id": runtime["id"],
            "runtime_status": runtime.get("status", "queued"),
            "agent_profile": profile,
            "profile_note": note,
        }
    except Exception as exc:
        record_task_runtime(
            task_record["id"],
            "",
            "failed",
            error=f"{type(exc).__name__}: {exc}",
            db_path=db_path,
        )
        return {
            "runtime_task_id": None,
            "runtime_status": "dispatch_failed",
            "error": f"{type(exc).__name__}: {exc}",
            "agent_profile": profile,
            "profile_note": note,
        }

NETWORK_MODES = ("offline", "local_network", "internet_research")


@dataclass(frozen=True)
class SpecialistAgent:
    id: str
    name: str
    role: str
    access: str
    max_autonomy_level: int


SPECIALIST_AGENTS: tuple[SpecialistAgent, ...] = (
    SpecialistAgent("ORIN", "ORIN — Coordinator", "Planning, reasoning, task decomposition, delegation, verification", "All agent interfaces", 2),
    SpecialistAgent("NOVA", "NOVA — Research", "Research, web discovery, GitHub, documentation, knowledge extraction", "Search and read tools", 1),
    SpecialistAgent("VESK", "VESK — Execution", "Browser, desktop, files, terminal, code, development", "Permission-controlled execution", 2),
    SpecialistAgent("LUMA", "LUMA — Vision", "Camera, screenshots, OCR, objects, visual context", "Approved camera and screen sources", 1),
    SpecialistAgent("KIRA", "KIRA — Personal AI", "Conversation, personality, voice, user memory, reminders", "Personal memory and communication", 1),
    SpecialistAgent("DASH", "DASH — Monitoring", "System status, task reports, errors, audit logs", "Read-only monitoring by default", 0),
    SpecialistAgent("LOOP", "LOOP — Automation", "Schedules, event triggers, recurring tasks, workflow recovery", "Approved automation tools", 2),
)


class AutonomyPolicyEngine:
    """Enforces 4-level local autonomy: 0 Observe, 1 Routine, 2 Controlled, 3 Sensitive."""

    SENSITIVE_VERBS = ("install", "delete", "remove", "shutdown", "wipe", "registry", "sudo", "startup")
    CONTROLLED_VERBS = ("write", "edit", "run_test", "schedule", "git_commit")
    ROUTINE_VERBS = ("search", "organise", "organize", "report", "summarize", "summarise")
    OBSERVE_VERBS = ("plan", "think", "read", "inspect", "analyze", "analyse", "view", "list", "check", "status")

    @classmethod
    def classify(cls, action: str) -> int:
        a = (action or "").strip().lower()
        if any(v in a for v in cls.SENSITIVE_VERBS):
            return 3
        if any(v in a for v in cls.CONTROLLED_VERBS):
            return 2
        if any(v in a for v in cls.ROUTINE_VERBS):
            return 1
        if any(v in a for v in cls.OBSERVE_VERBS):
            return 0
        # Unknown actions fail closed and require an explicit user approval.
        return 3

    @classmethod
    def authorize(cls, agent_id: str, action: str, approved: bool = False) -> dict[str, Any]:
        level = cls.classify(action)
        agent = next((ag for ag in SPECIALIST_AGENTS if ag.id == agent_id.upper()), None)
        if agent is None:
            return {"allowed": False, "level": level, "reason": f"Unknown agent {agent_id}"}
        if level >= 3 and not approved:
            return {"allowed": False, "level": level, "requires_approval": True, "reason": "Level 3 (Sensitive) requires explicit user approval"}
        if level > agent.max_autonomy_level and not approved:
            return {"allowed": False, "level": level, "requires_approval": True, "reason": f"{agent.id} max level is {agent.max_autonomy_level}"}
        return {"allowed": True, "level": level, "requires_approval": False, "reason": "Authorized"}


def _init_db(db_path: Path = DB_PATH) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            agent_id TEXT NOT NULL,
            status TEXT NOT NULL,
            autonomy_level INTEGER NOT NULL,
            created_at REAL NOT NULL,
            result TEXT
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS audit_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts REAL NOT NULL,
            agent_id TEXT NOT NULL,
            action TEXT NOT NULL,
            decision TEXT NOT NULL,
            detail TEXT
        )
    """)
    conn.commit()
    return conn


def create_task(title: str, agent_id: str = "ORIN", action: str = "plan", approved: bool = False, db_path: Path = DB_PATH) -> dict[str, Any]:
    # Classify both the declared operation and the user-visible task text;
    # a harmless action label must not hide a destructive instruction.
    policy_action = f"{action} {title}"
    auth = AutonomyPolicyEngine.authorize(agent_id, policy_action, approved=approved)
    tid = f"task_{time.time_ns()}"
    status = "QUEUED" if auth["allowed"] else "WAITING_APPROVAL"
    conn = _init_db(db_path)
    try:
        conn.execute(
            "INSERT INTO tasks (id, title, agent_id, status, autonomy_level, created_at, result) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (tid, title.strip(), agent_id.upper(), status, auth["level"], time.time(), json.dumps({"auth": auth, "action": policy_action, "requested_action": action})),
        )
        conn.execute(
            "INSERT INTO audit_events (ts, agent_id, action, decision, detail) VALUES (?, ?, ?, ?, ?)",
            (time.time(), agent_id.upper(), policy_action, "ALLOWED" if auth["allowed"] else "BLOCKED", auth["reason"]),
        )
        conn.commit()
    finally:
        conn.close()
    return {"id": tid, "title": title, "agent_id": agent_id.upper(), "status": status, "auth": auth}



def approve_task(task_id: str, db_path: Path = DB_PATH) -> dict[str, Any] | None:
    """Approve one pending task as an explicit authenticated user action."""
    conn = _init_db(db_path)
    try:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT title, agent_id, status, autonomy_level, result FROM tasks WHERE id = ?", (task_id,)).fetchone()
        if row is None:
            return None
        title, agent_id, status, level, raw_result = row
        if status != "WAITING_APPROVAL":
            return {"ok": False, "id": task_id, "status": status, "reason": "Only a task waiting for approval can be approved"}
        metadata = json.loads(raw_result or "{}")
        action = str(metadata.get("action") or "")
        auth = AutonomyPolicyEngine.authorize(agent_id, action, approved=True)
        if not auth.get("allowed"):
            return {"ok": False, "id": task_id, "status": status, "reason": auth.get("reason", "Approval policy rejected this task")}
        metadata["auth"] = auth
        metadata["approved_at"] = time.time()
        conn.execute("UPDATE tasks SET status = 'APPROVED', result = ? WHERE id = ? AND status = 'WAITING_APPROVAL'", (json.dumps(metadata), task_id))
        conn.execute("INSERT INTO audit_events (ts, agent_id, action, decision, detail) VALUES (?, ?, ?, ?, ?)", (time.time(), agent_id, action, "APPROVED", f"User approved task {task_id}: {title}"))
        conn.commit()
        return {"ok": True, "id": task_id, "title": title, "agent_id": agent_id, "status": "APPROVED", "autonomy_level": level, "action": action}
    finally:
        conn.close()

def record_task_runtime(task_id: str, runtime_task_id: str, runtime_status: str, error: str = "", db_path: Path = DB_PATH) -> bool:
    """Link an ORIN control-plane task to the shared TaskEngine record."""
    conn = _init_db(db_path)
    try:
        row = conn.execute("SELECT result FROM tasks WHERE id = ?", (task_id,)).fetchone()
        if row is None:
            return False
        metadata = json.loads(row[0] or "{}")
        metadata["runtime_task_id"] = runtime_task_id
        metadata["runtime_status"] = runtime_status
        if error:
            metadata["dispatch_error"] = error[:500]
        conn.execute("UPDATE tasks SET status = ?, result = ? WHERE id = ?", ("DISPATCHED" if runtime_task_id else "DISPATCH_FAILED", json.dumps(metadata), task_id))
        conn.commit()
        return True
    finally:
        conn.close()

def sync_task_runtime_status(task_id: str, runtime_task: dict, db_path: Path = DB_PATH) -> bool:
    """Mirror the shared TaskEngine's current lifecycle state into ORIN's dashboard row."""
    runtime_status = str(runtime_task.get("status") or "unknown").lower()
    status_map = {
        "queued": "QUEUED", "scheduled": "QUEUED", "running": "RUNNING",
        "waiting_quota": "WAITING_MODEL", "done": "COMPLETED",
        "failed": "FAILED", "cancelled": "CANCELLED",
    }
    conn = _init_db(db_path)
    try:
        row = conn.execute("SELECT result FROM tasks WHERE id = ?", (task_id,)).fetchone()
        if row is None:
            return False
        metadata = json.loads(row[0] or "{}")
        metadata["runtime_status"] = runtime_status
        if runtime_task.get("result"):
            metadata["runtime_result_preview"] = str(runtime_task.get("result"))[:1000]
        conn.execute("UPDATE tasks SET status = ?, result = ? WHERE id = ?",
                     (status_map.get(runtime_status, "DISPATCHED"), json.dumps(metadata), task_id))
        conn.commit()
        return True
    finally:
        conn.close()

def agent_presence_board(
    stale_seconds: float = 600.0,
    db_path: Path = DB_PATH,
) -> list[dict[str, Any]]:
    """Derive per-agent presence from recent tasks (agent-status-dashboard pattern).

    Status vocabulary (honest, derived — never fake CONNECTED):
    working | waiting | completed | idle | blocked | error | idle (stale)
    """
    tasks = list_recent_tasks(limit=80, db_path=db_path)
    now = time.time()
    by_agent: dict[str, list[dict[str, Any]]] = {ag.id: [] for ag in SPECIALIST_AGENTS}
    for t in tasks:
        aid = str(t.get("agent_id") or "").upper()
        if aid in by_agent:
            by_agent[aid].append(t)

    board: list[dict[str, Any]] = []
    for ag in SPECIALIST_AGENTS:
        rows = by_agent.get(ag.id) or []
        latest = rows[0] if rows else None
        status = "idle"
        task_name = None
        task_id = None
        updated_at = None
        stale = False
        if latest:
            task_name = latest.get("title")
            task_id = latest.get("id")
            updated_at = float(latest.get("created_at") or 0)
            raw = str(latest.get("status") or "").upper()
            if "ERROR" in raw or "FAILED" in raw:
                status = "error"
            elif "WAITING" in raw or "APPROVAL" in raw:
                status = "waiting"
            elif "BLOCK" in raw or "DENIED" in raw:
                status = "blocked"
            elif raw in ("COMPLETED", "DONE", "SUCCESS"):
                status = "completed"
            elif raw in ("QUEUED", "RUNNING", "DISPATCHED", "IN_PROGRESS", "ACTIVE"):
                status = "working"
            else:
                status = "idle"
            if status == "working" and updated_at and (now - updated_at) > stale_seconds:
                status = "idle"
                stale = True
        profile, note = task_engine_profile_for(ag.id)
        board.append(
            {
                "id": ag.id,
                "name": ag.name,
                "role": ag.role,
                "access": ag.access,
                "max_autonomy_level": ag.max_autonomy_level,
                "status": status,
                "stale": stale,
                "task_name": task_name,
                "task_id": task_id,
                "updated_at": updated_at,
                "task_engine_profile": profile,
                "profile_note": note,
                "task_count": len(rows),
            }
        )
    return board


def list_recent_tasks(limit: int = 15, db_path: Path = DB_PATH) -> list[dict[str, Any]]:
    conn = _init_db(db_path)
    try:
        rows = conn.execute(
            "SELECT id, title, agent_id, status, autonomy_level, created_at, result FROM tasks ORDER BY created_at DESC LIMIT ?",
            (limit,),
        ).fetchall()
        items = []
        for r in rows:
            item = {"id": r[0], "title": r[1], "agent_id": r[2], "status": r[3], "autonomy_level": r[4], "created_at": r[5]}
            try:
                metadata = json.loads(r[6] or "{}")
                item["runtime_task_id"] = metadata.get("runtime_task_id")
                item["runtime_status"] = metadata.get("runtime_status")
                item["dispatch_error"] = metadata.get("dispatch_error")
            except (TypeError, ValueError):
                pass
            items.append(item)
        return items
    finally:
        conn.close()


RESOURCE_MODES = ("eco", "balanced", "performance")
HERMES_EVENT_TOPICS: tuple[str, ...] = (
    "ayat.user.message", "ayat.agent.started", "ayat.agent.delegated",
    "ayat.tool.requested", "ayat.tool.approved", "ayat.tool.completed",
    "ayat.memory.updated", "ayat.workflow.failed", "ayat.system.health",
    "ayat.github.changed",
)
OBSIDIAN_VAULT_DIR = BASE_DIR / "data" / "obsidian_vault"


def get_runtime_profile() -> dict[str, Any]:
    """Recommend local-first + cloud hybrid profile based on real PC hardware."""
    import psutil
    ram_gb = round(psutil.virtual_memory().total / (1024 ** 3), 2)
    cores = psutil.cpu_count(logical=True) or 1
    recommended = "eco" if ram_gb < 10 else ("balanced" if ram_gb <= 24 else "performance")
    return {
        "ram_gb": ram_gb,
        "logical_cores": cores,
        "recommended_mode": recommended,
        "deployment": "local_native_plus_cloud_ai",
        "event_topics": HERMES_EVENT_TOPICS,
        "obsidian_vault": str(OBSIDIAN_VAULT_DIR),
    }


def sync_obsidian_vault(note_title: str, content: str) -> dict[str, Any]:
    """Write a markdown knowledge note to AYAT's local Obsidian-compatible vault."""
    OBSIDIAN_VAULT_DIR.mkdir(parents=True, exist_ok=True)
    safe = "".join(c if c.isalnum() or c in ("-", "_", " ") else "_" for c in note_title).strip().replace(" ", "_") or "note"
    target = OBSIDIAN_VAULT_DIR / f"{safe}.md"
    target.write_text(content, encoding="utf-8")
    return {"ok": True, "path": str(target), "bytes": target.stat().st_size}

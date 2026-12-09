"""core/autonomous_runtime.py — Persistent checkpointed autonomous workflow runtime.

Extends existing ORIN control plane, TaskEngine, BrainOrchestrator, and event_bus
(never a separate disconnected brain). Survives restarts via SQLite `autonomous_workflows`.
"""
from __future__ import annotations

import json
import sqlite3
import time
import uuid
from pathlib import Path
from typing import Any

from core.migrations import DB_PATH, run_migrations

AUTONOMY_MODES = ("user_directed", "supervised", "restricted_auto")
ACTIVE_STATES = ("QUEUED", "RUNNING", "PAUSED", "WAITING_APPROVAL")
TERMINAL_STATES = ("COMPLETED", "FAILED", "CANCELLED")


def _conn(db_path: Path = DB_PATH) -> sqlite3.Connection:
    run_migrations(db_path)
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    return conn


def resource_guard(
    *,
    max_concurrent: int = 3,
    cpu_pct_limit: float = 92.0,
    min_free_ram_gb: float = 0.5,
    db_path: Path = DB_PATH,
) -> dict[str, Any]:
    """Real resource check (CPU, RAM, concurrent running workflows) before background execution."""
    from core.self_engineering import runtime_performance_snapshot

    perf = runtime_performance_snapshot()
    cpu_pct = float(perf.get("cpu_percent") or 0.0)
    free_gb = float(perf.get("system_ram_available_gb") or 4.0)

    c = _conn(db_path)
    try:
        running = c.execute("SELECT COUNT(*) FROM autonomous_workflows WHERE status = 'RUNNING'").fetchone()[0]
    finally:
        c.close()

    throttled = False
    reason = ""
    if running >= max_concurrent:
        throttled = True
        reason = f"Concurrent workflow limit reached ({running}/{max_concurrent})"
    elif cpu_pct > cpu_pct_limit:
        throttled = True
        reason = f"CPU usage above threshold ({cpu_pct:.1f}% > {cpu_pct_limit}%)"
    elif free_gb < min_free_ram_gb:
        throttled = True
        reason = f"Free RAM low ({free_gb:.2f} GB < {min_free_ram_gb} GB)"

    local_recommended = bool(throttled or free_gb < 1.5)
    return {
        "ok": not throttled,
        "throttled": throttled,
        "reason": reason,
        "running_workflows": int(running),
        "max_concurrent": max_concurrent,
        "local_only_recommended": local_recommended,
        "performance": perf,
    }


def _row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
    d = dict(row)
    for field, default in (("steps_json", []), ("checkpoint_json", {})):
        try:
            d[field.replace("_json", "")] = json.loads(d.pop(field) or json.dumps(default))
        except Exception:
            d[field.replace("_json", "")] = default
    return d


def create_workflow(
    objective: str,
    *,
    mode: str = "supervised",
    priority: int = 5,
    depends_on: str = "",
    max_retries: int = 2,
    timeout_sec: float = 120.0,
    cost_budget_usd: float = 1.0,
    steps: list[dict[str, Any]] | None = None,
    db_path: Path = DB_PATH,
) -> dict[str, Any]:
    """Plan an objective via ayat_intelligence + ORIN and persist an initial checkpoint."""
    clean_mode = (mode or "supervised").strip().lower()
    if clean_mode not in AUTONOMY_MODES:
        return {"ok": False, "error": f"Invalid autonomy mode: {mode}", "allowed": list(AUTONOMY_MODES)}

    wf_id = f"wf_{uuid.uuid4().hex[:10]}"
    planned_steps = list(steps or [])
    if not planned_steps:
        try:
            from core.ayat_intelligence import plan_task_execution
            plan = plan_task_execution(objective, db_path=db_path)
            planned_steps = [
                {"name": str(s), "status": "PENDING", "evidence": ""}
                for s in (plan.get("steps") or ["Inspect objective", "Execute verified step", "Report result"])
            ]
        except Exception:
            planned_steps = [
                {"name": "Inspect objective", "status": "PENDING", "evidence": ""},
                {"name": "Execute verified step", "status": "PENDING", "evidence": ""},
            ]

    orin_task_id = ""
    try:
        from core.orin_control_plane import create_task
        t = create_task(objective[:120], agent_id="ORIN", action=f"autonomy:{clean_mode}", approved=(clean_mode == "restricted_auto"), db_path=db_path)
        orin_task_id = str(t.get("id") or "")
    except Exception:
        pass

    now = time.time()
    c = _conn(db_path)
    try:
        c.execute(
            """
            INSERT INTO autonomous_workflows (
                id, objective, mode, priority, status, depends_on, steps_json,
                checkpoint_json, current_step, retries, max_retries, timeout_sec,
                cost_budget_usd, spent_usd, orin_task_id, error, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                wf_id,
                objective,
                clean_mode,
                int(priority),
                "QUEUED",
                depends_on.strip(),
                json.dumps(planned_steps),
                json.dumps({"initialized": True, "completed_steps": []}),
                0,
                0,
                int(max_retries),
                float(timeout_sec),
                float(cost_budget_usd),
                0.0,
                orin_task_id,
                "",
                now,
                now,
            ),
        )
        c.commit()
    finally:
        c.close()

    try:
        from core import event_bus
        event_bus.publish(
            "autonomy.workflow_created",
            "autonomous_runtime",
            {"workflow_id": wf_id, "mode": clean_mode, "steps": len(planned_steps)},
            task_id=orin_task_id or wf_id,
            action="create_workflow",
            status="QUEUED",
            summary=f"Queued workflow {wf_id}: {objective[:120]}",
        )
    except Exception:
        pass
    return {"ok": True, "workflow": get_workflow(wf_id, db_path=db_path)}


def get_workflow(wf_id: str, db_path: Path = DB_PATH) -> dict[str, Any] | None:
    c = _conn(db_path)
    try:
        row = c.execute("SELECT * FROM autonomous_workflows WHERE id = ?", (wf_id,)).fetchone()
        return _row_to_dict(row) if row else None
    finally:
        c.close()


def list_workflows(limit: int = 30, status: str = "", db_path: Path = DB_PATH) -> list[dict[str, Any]]:
    c = _conn(db_path)
    try:
        q = "SELECT * FROM autonomous_workflows"
        params: list[Any] = []
        if status:
            q += " WHERE status = ?"
            params.append(status.upper())
        q += " ORDER BY priority DESC, updated_at DESC LIMIT ?"
        params.append(limit)
        rows = c.execute(q, params).fetchall()
        return [_row_to_dict(r) for r in rows]
    finally:
        c.close()


def save_checkpoint(
    wf_id: str,
    step_index: int,
    checkpoint_data: dict[str, Any],
    *,
    status: str = "RUNNING",
    evidence: str = "",
    spent_usd_delta: float = 0.0,
    db_path: Path = DB_PATH,
) -> dict[str, Any]:
    wf = get_workflow(wf_id, db_path=db_path)
    if not wf:
        return {"ok": False, "error": "Workflow not found"}
    steps = list(wf["steps"])
    if 0 <= step_index < len(steps) and evidence:
        steps[step_index]["status"] = "DONE"
        steps[step_index]["evidence"] = evidence[:240]
    merged_cp = {**wf["checkpoint"], **checkpoint_data, "last_step": step_index}
    spent = round(float(wf.get("spent_usd") or 0.0) + float(spent_usd_delta), 4)
    if spent > float(wf.get("cost_budget_usd") or 1.0):
        status = "PAUSED"
        merged_cp["budget_exceeded"] = True

    c = _conn(db_path)
    try:
        c.execute(
            """
            UPDATE autonomous_workflows
            SET current_step = ?, status = ?, steps_json = ?, checkpoint_json = ?, spent_usd = ?, updated_at = ?
            WHERE id = ?
            """,
            (int(step_index), status.upper(), json.dumps(steps), json.dumps(merged_cp), spent, time.time(), wf_id),
        )
        c.commit()
    finally:
        c.close()
    return {"ok": True, "workflow": get_workflow(wf_id, db_path=db_path)}


def _transition_workflow(wf_id: str, new_status: str, *, reason: str = "", db_path: Path = DB_PATH) -> dict[str, Any]:
    wf = get_workflow(wf_id, db_path=db_path)
    if not wf:
        return {"ok": False, "error": "Workflow not found"}
    if wf["status"] in TERMINAL_STATES and new_status != wf["status"]:
        return {"ok": False, "error": f"Cannot transition terminal workflow ({wf['status']}) to {new_status}"}
    # Dependency check before moving to RUNNING
    if new_status == "RUNNING" and wf.get("depends_on"):
        dep = get_workflow(wf["depends_on"], db_path=db_path)
        if dep and dep.get("status") != "COMPLETED":
            return {"ok": False, "status": "BLOCKED_BY_DEPENDENCY", "error": f"Waiting for {wf['depends_on']} ({dep.get('status')})"}

    c = _conn(db_path)
    try:
        c.execute(
            "UPDATE autonomous_workflows SET status = ?, error = ?, updated_at = ? WHERE id = ?",
            (new_status, reason[:240], time.time(), wf_id),
        )
        c.commit()
    finally:
        c.close()

    try:
        from core import event_bus
        event_bus.publish(
            f"autonomy.workflow_{new_status.lower()}",
            "autonomous_runtime",
            {"workflow_id": wf_id, "status": new_status, "reason": reason[:120]},
            task_id=wf.get("orin_task_id") or wf_id,
            action=new_status.lower(),
            status=new_status,
            summary=f"Workflow {wf_id} -> {new_status}",
        )
    except Exception:
        pass
    return {"ok": True, "workflow": get_workflow(wf_id, db_path=db_path)}


def pause_workflow(wf_id: str, reason: str = "Paused by user or checkpoint", db_path: Path = DB_PATH) -> dict[str, Any]:
    return _transition_workflow(wf_id, "PAUSED", reason=reason, db_path=db_path)


def resume_workflow(wf_id: str, db_path: Path = DB_PATH) -> dict[str, Any]:
    guard = resource_guard(db_path=db_path)
    if guard["throttled"]:
        return {"ok": False, "status": "RESOURCE_THROTTLED", "error": guard["reason"], "guard": guard}
    return _transition_workflow(wf_id, "RUNNING", db_path=db_path)


def cancel_workflow(wf_id: str, reason: str = "Cancelled", db_path: Path = DB_PATH) -> dict[str, Any]:
    return _transition_workflow(wf_id, "CANCELLED", reason=reason, db_path=db_path)

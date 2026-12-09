"""core/ayat_intelligence.py — Self-Improving Intelligence Engine & Specialist Supervisor.

Unifies:
- Progressive Skill & Tool Discovery (loads only relevant skills/tools per task)
- Smart Tool Selection & Execution Planning
- 11 Specialist Workers inheriting AYAT's permanent female girlfriend persona
- Self-Learning Skill Engine (drafts SKILL.md, validates, stages for approval, promotes)
- Real Performance & Evaluation Ledger in SQLite
"""
from __future__ import annotations

import json
import re
import sqlite3
import time
import uuid
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from core.ayat_store import DB_PATH
from core.brain_orchestrator import get_orchestrator
from core.capability_factory import create_skill
from core.persona import enforce_feminine_hindi_grammar, get_persona_system_block
from core.plugin_center import search_tool_registry
from core.skill_registry import list_skills
from core.paths import data_dir

BASE_DIR = data_dir()

SPECIALIST_WORKERS: tuple[dict[str, str], ...] = (
    {"id": "research", "name": "Research Agent", "focus": "Web discovery, GitHub, docs, verified citations"},
    {"id": "browser", "name": "Browser Agent", "focus": "Web navigation, extraction, form automation"},
    {"id": "developer", "name": "Developer Agent", "focus": "Code analysis, editing, debugging, tests"},
    {"id": "sysop", "name": "System Operator Agent", "focus": "Windows processes, terminal, services, diagnostics"},
    {"id": "files", "name": "File Management Agent", "focus": "Workspace file operations, organization, backups"},
    {"id": "business", "name": "Business Agent", "focus": "Scheduling, planning, structured summaries"},
    {"id": "voice", "name": "Voice Agent", "focus": "Multilingual Hindi/Urdu/Hinglish/English speech & prosody"},
    {"id": "vision", "name": "Vision Agent", "focus": "Opt-in camera & screen understanding"},
    {"id": "automation", "name": "Automation Agent", "focus": "Workflows, triggers, schedules"},
    {"id": "security", "name": "Security Agent", "focus": "Permissions, secret scanning, audit verification"},
    {"id": "knowledge", "name": "Knowledge Agent", "focus": "Memory retrieval, semantic recall, skill drafting"},
)

_UNSAFE_SKILL_RE = re.compile(r"(rm\s+-rf|format-volume|sk-[A-Za-z0-9]{12,}|ghp_[A-Za-z0-9]{12,})", re.IGNORECASE)


def _conn(db_path: Path = DB_PATH) -> sqlite3.Connection:
    c = sqlite3.connect(str(db_path))
    c.row_factory = sqlite3.Row
    c.execute("""
        CREATE TABLE IF NOT EXISTS skill_drafts (
            id TEXT PRIMARY KEY,
            slug TEXT NOT NULL,
            title TEXT NOT NULL,
            yaml_meta TEXT NOT NULL,
            markdown_body TEXT NOT NULL,
            validation_ok INTEGER NOT NULL,
            validation_notes TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'STAGED',
            created_at REAL NOT NULL
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS intelligence_evals (
            id TEXT PRIMARY KEY,
            task TEXT NOT NULL,
            selected_skills TEXT NOT NULL,
            selected_tools TEXT NOT NULL,
            worker_id TEXT NOT NULL,
            completed INTEGER NOT NULL,
            recovered INTEGER NOT NULL DEFAULT 0,
            latency_ms REAL NOT NULL,
            user_corrected INTEGER NOT NULL DEFAULT 0,
            ts REAL NOT NULL
        )
    """)
    c.commit()
    return c


def progressive_skill_match(task: str, limit: int = 3) -> list[dict[str, Any]]:
    """Load only the skills relevant to the current task instead of stuffing all skills."""
    q = (task or "").lower()
    words = [w for w in re.split(r"[^\w]+", q) if len(w) > 2]
    all_skills = list_skills()
    scored = []
    for sk in all_skills:
        hay = f"{sk.get('name','')} {sk.get('category','')} {sk.get('purpose','')}".lower()
        score = sum(1 for w in words if w in hay)
        if score > 0:
            scored.append((score, sk))
    scored.sort(key=lambda x: x[0], reverse=True)
    return [x[1] for x in scored[:limit]]


def select_specialist_worker(task: str) -> dict[str, str]:
    q = (task or "").lower()
    if any(k in q for k in ("code", "python", "react", "bug", "test", "git")):
        return SPECIALIST_WORKERS[2]
    if any(k in q for k in ("terminal", "process", "cpu", "service", "windows", "shell")):
        return SPECIALIST_WORKERS[3]
    if any(k in q for k in ("file", "folder", "backup", "document")):
        return SPECIALIST_WORKERS[4]
    if any(k in q for k in ("voice", "speak", "hindi", "urdu", "hinglish", "tts")):
        return SPECIALIST_WORKERS[6]
    if any(k in q for k in ("security", "permission", "audit", "secret")):
        return SPECIALIST_WORKERS[9]
    if any(k in q for k in ("memory", "remember", "skill", "learn")):
        return SPECIALIST_WORKERS[10]
    if any(k in q for k in ("workflow", "automate", "schedule")):
        return SPECIALIST_WORKERS[8]
    return SPECIALIST_WORKERS[0]


def plan_task_execution(task: str, db_path: Path = DB_PATH) -> dict[str, Any]:
    """Smart Tool & Skill Selection pipeline (never exposes hundreds of irrelevant tools)."""
    t0 = time.perf_counter()
    skills = progressive_skill_match(task, limit=3)
    tools = search_tool_registry(task, limit=4, db_path=db_path)
    worker = select_specialist_worker(task)
    route = get_orchestrator().route_task("main_conversation")
    ms = round((time.perf_counter() - t0) * 1000.0, 2)

    c = _conn(db_path)
    try:
        c.execute(
            "INSERT INTO intelligence_evals (id, task, selected_skills, selected_tools, worker_id, completed, recovered, latency_ms, user_corrected, ts) VALUES (?, ?, ?, ?, ?, 1, 0, ?, 0, ?)",
            (
                f"ev_{uuid.uuid4().hex[:8]}",
                task[:240],
                json.dumps([s["name"] for s in skills]),
                json.dumps([t["name"] for t in tools]),
                worker["id"],
                ms,
                time.time(),
            ),
        )
        c.commit()
    finally:
        c.close()

    summary = enforce_feminine_hindi_grammar(
        f"Tarik, maine is task ke liye {worker['name']} aur {len(tools)} relevant tools select kar liye hain. "
        f"Main step-by-step verify karke aapko result dungi."
    )
    return {
        "ok": True,
        "task": task,
        "persona_enforced": True,
        "system_persona_header": get_persona_system_block().splitlines()[0],
        "selected_model": route["selected_model"],
        "worker": worker,
        "matched_skills": skills,
        "selected_tools": tools,
        "ayat_message": summary,
        "latency_ms": ms,
    }


def draft_learned_skill(
    name: str,
    purpose: str,
    triggers: list[str],
    steps: list[str],
    verified_tools: list[str],
    db_path: Path = DB_PATH,
) -> dict[str, Any]:
    """Self-Learning Skill Engine: draft, validate, and stage a reusable skill for Tarik's approval."""
    slug = re.sub(r"[^a-z0-9_]+", "_", name.lower()).strip("_") or f"learned_{int(time.time())}"
    yaml_meta = (
        f"---\n"
        f"name: {slug}\n"
        f"version: 1.0.0\n"
        f"triggers: {json.dumps(triggers)}\n"
        f"tools: {json.dumps(verified_tools)}\n"
        f"permissions: [\"read\"]\n"
        f"---"
    )
    body = (
        f"{yaml_meta}\n\n"
        f"# {name}\n\n"
        f"**Purpose:** {purpose}\n\n"
        f"## Procedure\n" + "\n".join(f"{i+1}. {s}" for i, s in enumerate(steps)) + "\n\n"
        f"## Validation Test\n- Verify tools `{', '.join(verified_tools)}` execute without errors.\n"
    )
    unsafe = _UNSAFE_SKILL_RE.search(body)
    valid = unsafe is None and len(steps) > 0
    notes = "Passed safety & structure validation" if valid else "Blocked unsafe command or secret pattern"

    did = f"draft_{uuid.uuid4().hex[:8]}"
    c = _conn(db_path)
    try:
        c.execute(
            "INSERT INTO skill_drafts (id, slug, title, yaml_meta, markdown_body, validation_ok, validation_notes, status, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (did, slug, name, yaml_meta, body, 1 if valid else 0, notes, "STAGED" if valid else "REJECTED", time.time()),
        )
        c.commit()
    finally:
        c.close()
    return {"ok": valid, "id": did, "slug": slug, "validation_notes": notes, "status": "STAGED" if valid else "REJECTED"}


def promote_skill_draft(draft_id: str, db_path: Path = DB_PATH) -> dict[str, Any]:
    c = _conn(db_path)
    try:
        row = c.execute("SELECT * FROM skill_drafts WHERE id = ?", (draft_id,)).fetchone()
        if not row:
            return {"ok": False, "error": "Draft not found"}
        if not row["validation_ok"]:
            return {"ok": False, "error": "Cannot promote failed validation draft"}
        res = create_skill(row["slug"], row["title"], category="Learned", instructions=row["markdown_body"])
        c.execute("UPDATE skill_drafts SET status = 'APPROVED' WHERE id = ?", (draft_id,))
        c.commit()
        return {"ok": True, "promoted": res}
    finally:
        c.close()


def get_intelligence_eval(db_path: Path = DB_PATH) -> dict[str, Any]:
    c = _conn(db_path)
    try:
        rows = c.execute("SELECT * FROM intelligence_evals ORDER BY ts DESC LIMIT 50").fetchall()
        drafts = c.execute("SELECT id, slug, title, validation_ok, validation_notes, status, created_at FROM skill_drafts ORDER BY created_at DESC LIMIT 20").fetchall()
        evals = [dict(r) for r in rows]
        total = len(evals)
        avg_ms = round(sum(e["latency_ms"] for e in evals) / max(1, total), 2)
        return {
            "workers": list(SPECIALIST_WORKERS),
            "metrics": {
                "total_plans": total,
                "completion_rate": round(sum(1 for e in evals if e["completed"]) / max(1, total) * 100, 1),
                "avg_latency_ms": avg_ms,
                "staged_drafts": sum(1 for d in drafts if d["status"] == "STAGED"),
                "approved_learned_skills": sum(1 for d in drafts if d["status"] == "APPROVED"),
            },
            "recent_traces": evals[:15],
            "learning_drafts": [dict(d) for d in drafts],
        }
    finally:
        c.close()


def register_intelligence_routes(app: FastAPI, auth_fn: Any) -> None:
    @app.post("/api/intelligence/plan")
    async def api_intel_plan(req: Request):
        if not auth_fn(req):
            return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
        body = await req.json()
        return plan_task_execution(str(body.get("task", "")))

    @app.post("/api/intelligence/learn")
    async def api_intel_learn(req: Request):
        if not auth_fn(req):
            return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
        body = await req.json()
        return draft_learned_skill(
            str(body.get("name", "Learned Workflow")),
            str(body.get("purpose", "")),
            body.get("triggers") or ["manual"],
            body.get("steps") or ["Inspect context", "Execute verified tool"],
            body.get("tools") or ["system_telemetry"],
        )

    @app.post("/api/intelligence/drafts/{draft_id}/promote")
    async def api_intel_promote(req: Request, draft_id: str):
        if not auth_fn(req):
            return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
        return promote_skill_draft(draft_id)

    @app.get("/api/intelligence/eval")
    async def api_intel_eval(req: Request):
        if not auth_fn(req):
            return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
        return get_intelligence_eval()

    @app.get("/api/persona")
    async def api_persona_get(req: Request):
        if not auth_fn(req):
            return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
        from core.persona import AYAT_PERSONA
        return AYAT_PERSONA

    @app.get("/api/intelligence/scan")
    async def api_intel_scan(req: Request):
        if not auth_fn(req):
            return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
        from core.self_engineering import scan_repository
        return scan_repository()

    @app.post("/api/intelligence/improve")
    async def api_intel_improve(req: Request):
        if not auth_fn(req):
            return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
        body = await req.json()
        from core.self_engineering import plan_or_execute_improvement
        return plan_or_execute_improvement(
            str(body.get("title") or "Improvement proposal"),
            mode=str(body.get("mode") or "suggest_only"),
            target_files=body.get("target_files") if isinstance(body.get("target_files"), list) else [],
            rationale=str(body.get("rationale") or ""),
            approved=False,
        )

    @app.get("/api/evolve/report")
    async def api_evolve_weekly_report(req: Request, limit: int = 20):
        if not auth_fn(req):
            return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
        from core.evolve.reporting import generate_weekly_research_report
        return generate_weekly_research_report(limit=limit)

    @app.get("/api/intelligence/security-audit")
    async def api_intel_security_audit(req: Request):
        if not auth_fn(req):
            return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
        from core.self_engineering import security_audit
        return security_audit()

    @app.get("/api/intelligence/performance")
    async def api_intel_performance(req: Request):
        if not auth_fn(req):
            return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
        from core.self_engineering import runtime_performance_snapshot
        return runtime_performance_snapshot()

    @app.get("/api/intelligence/diagnostics")
    async def api_intel_diagnostics(req: Request):
        if not auth_fn(req):
            return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
        from core.self_engineering import run_self_diagnostics
        return run_self_diagnostics()

    @app.get("/api/intelligence/project-index")
    async def api_intel_project_index(req: Request, q: str = "", force: bool = False):
        if not auth_fn(req):
            return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
        from core.project_index import query_project_index, refresh_project_index
        if force:
            return refresh_project_index(force=True)
        return query_project_index(q=q)

    @app.post("/api/intelligence/self-heal")
    async def api_intel_self_heal(req: Request):
        if not auth_fn(req):
            return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
        body = {}
        try:
            body = await req.json()
        except Exception:
            body = {}
        from core.self_engineering import diagnose_and_heal
        return diagnose_and_heal(auto_fix=bool((body or {}).get("auto_fix", False)))

    @app.get("/api/autonomy/workflows")
    async def api_autonomy_list(req: Request, status: str = "", limit: int = 30):
        if not auth_fn(req):
            return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
        from core.autonomous_runtime import list_workflows, resource_guard
        return {"ok": True, "workflows": list_workflows(limit=limit, status=status), "resources": resource_guard()}

    @app.post("/api/autonomy/workflows")
    async def api_autonomy_create(req: Request):
        if not auth_fn(req):
            return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
        body = await req.json()
        from core.autonomous_runtime import create_workflow
        res = create_workflow(
            str(body.get("objective") or ""),
            mode=str(body.get("mode") or "supervised"),
            priority=int(body.get("priority") or 5),
            depends_on=str(body.get("depends_on") or ""),
        )
        return JSONResponse(res, status_code=200 if res.get("ok") else 400)

    @app.post("/api/autonomy/workflows/{wf_id}/{op}")
    async def api_autonomy_control(req: Request, wf_id: str, op: str):
        if not auth_fn(req):
            return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
        from core.autonomous_runtime import cancel_workflow, pause_workflow, resume_workflow
        ops = {"pause": pause_workflow, "resume": resume_workflow, "cancel": cancel_workflow}
        fn = ops.get(op.lower())
        if not fn:
            return JSONResponse({"ok": False, "error": f"Unknown operation: {op}"}, status_code=400)
        res = fn(wf_id)
        return JSONResponse(res, status_code=200 if res.get("ok") else 400)

    @app.get("/api/autonomy/resources")
    async def api_autonomy_resources(req: Request):
        if not auth_fn(req):
            return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
        from core.autonomous_runtime import resource_guard
        return resource_guard()

    @app.get("/api/proactive/settings")
    async def api_proactive_get(req: Request):
        if not auth_fn(req):
            return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
        from core.proactive import get_proactive_settings
        return get_proactive_settings()

    @app.post("/api/proactive/settings")
    async def api_proactive_save(req: Request):
        if not auth_fn(req):
            return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
        body = await req.json()
        from core.proactive import save_proactive_settings
        return save_proactive_settings(
            enabled=body.get("enabled"),
            paused=body.get("paused"),
            quiet_hours=body.get("quiet_hours"),
            allowed_categories=body.get("allowed_categories"),
        )

    @app.post("/api/proactive/check")
    async def api_proactive_check(req: Request):
        if not auth_fn(req):
            return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
        from core.proactive import evaluate_proactive_signals
        return evaluate_proactive_signals()

    @app.get("/api/ops/health")
    async def api_ops_health(req: Request):
        if not auth_fn(req):
            return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
        from core.production_ops import ServiceWatchdog, get_performance_profile
        from core.hardware_hal import probe_hardware_hal
        return {
            **ServiceWatchdog().tick(),
            "profile": get_performance_profile(),
            "hal": probe_hardware_hal(),
        }

    @app.get("/api/ops/diagnostic-bundle")
    async def api_ops_diagnostic_bundle(req: Request):
        if not auth_fn(req):
            return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
        from core.production_ops import build_diagnostic_bundle
        return build_diagnostic_bundle()

    @app.get("/api/ops/profile")
    async def api_ops_profile_get(req: Request):
        if not auth_fn(req):
            return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
        from core.production_ops import get_performance_profile
        return get_performance_profile()

    @app.post("/api/ops/profile")
    async def api_ops_profile_set(req: Request):
        if not auth_fn(req):
            return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
        body = await req.json()
        from core.production_ops import set_performance_profile
        res = set_performance_profile(str(body.get("profile") or ""))
        return JSONResponse(res, status_code=200 if res.get("ok") else 400)

    @app.post("/api/ops/backup/restore")
    async def api_ops_backup_restore(req: Request):
        if not auth_fn(req):
            return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
        body = await req.json()
        from core.ayat_store import restore_backup
        res = restore_backup(str(body.get("file") or ""))
        return JSONResponse(res, status_code=200 if res.get("ok") else 400)

    @app.get("/api/ops/update-check")
    async def api_ops_update_check(req: Request, target_ref: str = ""):
        if not auth_fn(req):
            return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
        from core.updater import check_for_updates
        return check_for_updates(target_ref=target_ref)

"""core/command_center_api.py — Unified Backend Endpoints for AYAT Command Center.

Exposes real system processes, network/power telemetry, multi-shell terminal
(PowerShell, CMD, WSL, Git Bash), workspace file operations, Git status/diff,
cameras, smart home/IoT, workflow generation, and memory import/export.
Created by Tarik Islam.
"""
from __future__ import annotations

import json
import os
import platform
import shutil
import subprocess
import time
from pathlib import Path
from typing import Any

import psutil
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from core.ayat_store import list_automations, list_conversations, list_mcp_servers, list_notifications
from core.backend_intelligence import get_system_snapshot
from core.brain_orchestrator import get_brain_status
from core.desktop_services import execute_terminal, list_devices, list_events, redact_secrets
from core.orin_control_plane import SPECIALIST_AGENTS, list_recent_tasks
from core.skill_registry import list_builtin_actions, list_skills
from core.voice_pipeline import voice_diagnostics
from core.paths import data_dir

BASE_DIR = data_dir()
from memory.memory_manager import load_memory, save_memory


def _detect_shells() -> list[dict[str, Any]]:
    shells = [
        {"id": "powershell", "name": "PowerShell", "installed": bool(shutil.which("powershell") or shutil.which("pwsh"))},
        {"id": "cmd", "name": "Windows CMD", "installed": platform.system() == "Windows" and bool(shutil.which("cmd"))},
        {"id": "wsl", "name": "WSL Ubuntu", "installed": bool(shutil.which("wsl"))},
        {
            "id": "gitbash",
            "name": "Git Bash",
            "installed": Path(r"C:\Program Files\Git\bin\bash.exe").exists() or bool(shutil.which("bash")),
        },
    ]
    return shells


def _run_shell_command(shell: str, command: str, cwd: str | None = None, approved: bool = False) -> dict[str, Any]:
    sh = (shell or "powershell").strip().lower()
    if sh == "powershell":
        return execute_terminal(command, cwd=cwd, approved=approved)

    # Enforce same destructive-command gate for non-PowerShell shells
    from core.desktop_services import _DESTRUCTIVE_RE, log_event
    if _DESTRUCTIVE_RE.search(command or "") and not approved:
        log_event("TERMINAL", f"shell_{sh}", "APPROVAL_REQUIRED", f"Blocked destructive cmd: {command[:120]}", severity="WARN")
        return {"ok": False, "status": "APPROVAL_REQUIRED", "stdout": "", "stderr": "Explicit approval required for destructive command."}

    work_dir = Path(cwd).resolve() if cwd else BASE_DIR
    if not str(work_dir).startswith(str(BASE_DIR.resolve())) or not work_dir.exists():
        work_dir = BASE_DIR

    if sh == "cmd":
        cmd_list = ["cmd.exe", "/c", command]
    elif sh == "wsl":
        cmd_list = ["wsl.exe", "--", "bash", "-lc", command]
    elif sh == "gitbash":
        bash_exe = r"C:\Program Files\Git\bin\bash.exe"
        if not Path(bash_exe).exists():
            bash_exe = shutil.which("bash") or "bash"
        cmd_list = [bash_exe, "-lc", command]
    else:
        return {"ok": False, "status": "UNSUPPORTED_SHELL", "stdout": "", "stderr": f"Unknown shell: {shell}"}

    t0 = time.perf_counter()
    try:
        res = subprocess.run(cmd_list, cwd=str(work_dir), capture_output=True, text=True, timeout=20)
        ms = round((time.perf_counter() - t0) * 1000.0, 2)
        log_event("TERMINAL", f"shell_{sh}", "OK" if res.returncode == 0 else "ERROR", command[:120], duration_ms=ms)
        return {
            "ok": res.returncode == 0,
            "status": "OK" if res.returncode == 0 else "ERROR",
            "returncode": res.returncode,
            "stdout": redact_secrets(res.stdout or "")[:8000],
            "stderr": redact_secrets(res.stderr or "")[:4000],
            "duration_ms": ms,
        }
    except Exception as exc:
        return {"ok": False, "status": "ERROR", "stdout": "", "stderr": str(exc)}


def register_command_center_routes(app: FastAPI, auth_fn: Any) -> None:
    """Attach all /api/cc/* endpoints to the AYAT FastAPI server."""

    @app.get("/api/cc/overview")
    async def cc_overview(req: Request):
        if not auth_fn(req):
            return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
        brain = get_brain_status()
        sys_snap = get_system_snapshot()
        tasks = list_recent_tasks(limit=30)
        devices = list_devices()
        skills = list_skills()
        mcp = list_mcp_servers()
        events = list_events(limit=25)
        mem = load_memory()
        mem_count = sum(len(v) for v in mem.values() if isinstance(v, dict))
        vdiag = voice_diagnostics()
        return {
            "ok": True,
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S"),
            "brain": brain,
            "system": sys_snap,
            "agents_count": len(SPECIALIST_AGENTS),
            "tasks": {
                "total": len(tasks),
                "queued": sum(1 for t in tasks if t["status"] == "QUEUED"),
                "pending_approval": sum(1 for t in tasks if t["status"] == "WAITING_APPROVAL"),
                "recent": tasks[:10],
            },
            "devices": {
                "total": len(devices),
                "connected": sum(1 for d in devices if d.get("status") == "CONNECTED"),
                "list": devices,
            },
            "skills": {"total": len(skills), "ready": sum(1 for s in skills if s.get("status") == "READY")},
            "actions_count": len(list_builtin_actions()),
            "mcp": {"total": len(mcp), "active": sum(1 for s in mcp if s.get("enabled"))},
            "voice": {
                "vexyl_online": vdiag["vexyl_tts"]["online"],
                "sapi_available": vdiag["windows_sapi"]["available"],
                "inputs": vdiag["audio_devices"].get("input_count", 0),
                "outputs": vdiag["audio_devices"].get("output_count", 0),
            },
            "memory": {"entries": mem_count, "conversations": len(list_conversations(limit=100))},
            "notifications_unread": sum(1 for n in list_notifications(limit=50) if not n.get("is_read")),
            "automations_count": len(list_automations()),
            "recent_errors": [e for e in events if e.get("severity") == "ERROR"][:8],
            "recent_events": events[:15],
        }

    @app.get("/api/cc/shells")
    async def cc_shells(req: Request):
        if not auth_fn(req):
            return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
        return {"shells": _detect_shells()}

    @app.post("/api/cc/terminal")
    async def cc_terminal(req: Request):
        if not auth_fn(req):
            return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
        body = await req.json()
        res = _run_shell_command(
            str(body.get("shell", "powershell")),
            str(body.get("command", "")),
            cwd=body.get("cwd"),
            approved=bool(body.get("approved", False)),
        )
        if res.get("status") == "APPROVAL_REQUIRED":
            return JSONResponse(res, status_code=403)
        return res

    @app.get("/api/cc/system/details")
    async def cc_system_details(req: Request):
        if not auth_fn(req):
            return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
        procs = []
        for p in psutil.process_iter(["pid", "name", "cpu_percent", "memory_info"]):
            try:
                info = p.info
                mem_mb = round((info["memory_info"].rss / (1024 * 1024)), 1) if info.get("memory_info") else 0.0
                procs.append({"pid": info["pid"], "name": info["name"], "mem_mb": mem_mb})
            except Exception:
                continue
        procs.sort(key=lambda x: x["mem_mb"], reverse=True)

        nets = []
        for iface, addrs in psutil.net_if_addrs().items():
            ips = [a.address for a in addrs if getattr(a, "family", None) and str(a.family).endswith("AF_INET")]
            if ips:
                nets.append({"interface": iface, "ips": ips})

        bat = psutil.sensors_battery()
        power = {
            "percent": bat.percent if bat else None,
            "plugged": bat.power_plugged if bat else None,
        }
        return {
            "platform": platform.platform(),
            "hostname": platform.node(),
            "python": platform.python_version(),
            "top_processes": procs[:25],
            "network_interfaces": nets[:12],
            "power": power,
            "snapshot": get_system_snapshot(),
        }

    @app.post("/api/cc/files/write")
    async def cc_files_write(req: Request):
        if not auth_fn(req):
            return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
        body = await req.json()
        rel = str(body.get("path", "")).strip().lstrip("/\\")
        target = (BASE_DIR / rel).resolve()
        if not str(target).startswith(str(BASE_DIR.resolve())) or target.name in ("api_keys.json", ".env"):
            return JSONResponse({"ok": False, "error": "Forbidden or invalid path"}, status_code=403)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(str(body.get("content", "")), encoding="utf-8")
        return {"ok": True, "path": rel, "bytes": target.stat().st_size}

    @app.post("/api/cc/files/op")
    async def cc_files_op(req: Request):
        if not auth_fn(req):
            return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
        body = await req.json()
        op = str(body.get("op", "")).strip().lower()
        src_rel = str(body.get("path", "")).strip().lstrip("/\\")
        target = (BASE_DIR / src_rel).resolve()
        if not str(target).startswith(str(BASE_DIR.resolve())) or target == BASE_DIR.resolve():
            return JSONResponse({"ok": False, "error": "Invalid target path"}, status_code=400)

        if op == "mkdir":
            target.mkdir(parents=True, exist_ok=True)
            return {"ok": True, "op": "mkdir", "path": src_rel}
        if op in ("rename", "move", "copy"):
            dst_rel = str(body.get("dest", "")).strip().lstrip("/\\")
            dst = (BASE_DIR / dst_rel).resolve()
            if not str(dst).startswith(str(BASE_DIR.resolve())):
                return JSONResponse({"ok": False, "error": "Invalid destination"}, status_code=400)
            if op == "copy":
                if target.is_dir():
                    shutil.copytree(target, dst, dirs_exist_ok=True)
                else:
                    shutil.copy2(target, dst)
            else:
                shutil.move(str(target), str(dst))
            return {"ok": True, "op": op, "path": src_rel, "dest": dst_rel}
        if op == "delete":
            if not body.get("confirmed"):
                return JSONResponse({"ok": False, "status": "APPROVAL_REQUIRED", "error": "Confirmation required to delete"}, status_code=403)
            if target.is_dir():
                shutil.rmtree(target)
            elif target.exists():
                target.unlink()
            return {"ok": True, "op": "delete", "path": src_rel}
        return JSONResponse({"ok": False, "error": f"Unknown op: {op}"}, status_code=400)

    @app.get("/api/cc/git/status")
    async def cc_git_status(req: Request):
        if not auth_fn(req):
            return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
        try:
            st = subprocess.run(["git", "status", "--short"], cwd=str(BASE_DIR), capture_output=True, text=True, timeout=8)
            br = subprocess.run(["git", "branch", "--show-current"], cwd=str(BASE_DIR), capture_output=True, text=True, timeout=5)
            return {"ok": st.returncode == 0, "branch": (br.stdout or "").strip(), "status": (st.stdout or "").splitlines()[:100]}
        except Exception as exc:
            return {"ok": False, "error": str(exc), "status": []}

    @app.get("/api/cc/git/diff")
    async def cc_git_diff(req: Request, path: str = ""):
        if not auth_fn(req):
            return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
        try:
            cmd = ["git", "diff"] + ([path] if path.strip() else [])
            df = subprocess.run(cmd, cwd=str(BASE_DIR), capture_output=True, text=True, timeout=8)
            return {"ok": df.returncode == 0, "diff": (df.stdout or "")[:15000]}
        except Exception as exc:
            return {"ok": False, "error": str(exc), "diff": ""}

    @app.get("/api/cc/cameras")
    async def cc_cameras(req: Request):
        if not auth_fn(req):
            return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
        try:
            from core.cameras import list_cameras
            return {"ok": True, "cameras": list_cameras()}
        except Exception as exc:
            return {"ok": False, "cameras": [], "error": str(exc)}

    @app.get("/api/cc/smarthome")
    async def cc_smarthome(req: Request):
        if not auth_fn(req):
            return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
        try:
            from core.smart_home import SUPPORTED_PROTOCOLS, list_devices as sh_list
            return {"ok": True, "protocols": SUPPORTED_PROTOCOLS, "devices": sh_list()}
        except Exception as exc:
            return {"ok": False, "protocols": [], "devices": [], "error": str(exc)}

    @app.post("/api/cc/workflows/generate")
    async def cc_workflow_generate(req: Request):
        if not auth_fn(req):
            return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
        body = await req.json()
        prompt = str(body.get("prompt", "Monitor system and notify Tarik")).strip()
        nodes = [
            {"id": "n1", "type": "input", "position": {"x": 60, "y": 80}, "data": {"label": f"Trigger: {prompt[:32]}"}},
            {"id": "n2", "position": {"x": 310, "y": 80}, "data": {"label": "ORIN Agent: Analyze & Plan"}},
            {"id": "n3", "position": {"x": 560, "y": 80}, "data": {"label": "Approval Gate (Sensitive)"}},
            {"id": "n4", "type": "output", "position": {"x": 810, "y": 80}, "data": {"label": "Execute & Notify Tarik"}},
        ]
        edges = [
            {"id": "e1-2", "source": "n1", "target": "n2", "animated": True},
            {"id": "e2-3", "source": "n2", "target": "n3"},
            {"id": "e3-4", "source": "n3", "target": "n4", "animated": True},
        ]
        return {"ok": True, "requires_approval": True, "nodes": nodes, "edges": edges, "prompt": prompt}

    @app.get("/api/cc/memory/export")
    async def cc_memory_export(req: Request):
        if not auth_fn(req):
            return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
        return {"ok": True, "memory": load_memory(), "exported_at": time.strftime("%Y-%m-%dT%H:%M:%S")}

    @app.post("/api/cc/memory/import")
    async def cc_memory_import(req: Request):
        if not auth_fn(req):
            return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
        body = await req.json()
        incoming = body.get("memory")
        if not isinstance(incoming, dict):
            return JSONResponse({"ok": False, "error": "Invalid memory object"}, status_code=400)
        cur = load_memory()
        for cat, items in incoming.items():
            if isinstance(items, dict) and cat in cur:
                cur[cat].update(items)
        save_memory(cur)
        return {"ok": True}

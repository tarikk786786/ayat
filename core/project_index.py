"""core/project_index.py — Persistent incremental repository & system intelligence index.

Implements Prompt 3 Section 10:
- Tracks architecture layers, modules, dependencies, APIs, SQLite schema,
  UI components, agents, actions, plugins, skills, tests, docs, and git commits.
- Incremental refresh uses (mtime_ns, size) file fingerprints stored in
  memory/project_index.json so repeated refreshes avoid unnecessary full rescans.
"""
from __future__ import annotations

import json
import re
import sqlite3
import subprocess
import time
from pathlib import Path
from typing import Any

from core.paths import app_dir, data_dir


def _default_index_path() -> Path:
    return data_dir() / "memory" / "project_index.json"


def _fingerprint_files(root: Path) -> dict[str, list[int]]:
    fps: dict[str, list[int]] = {}
    for sub in ("core", "actions", "plugins", "providers", "memory", "gui", "dashboard/web/src", "agents", "skills", "tools", "docs"):
        base = root / sub
        if not base.exists():
            continue
        for p in base.rglob("*"):
            if not p.is_file():
                continue
            if any(x in p.parts for x in ("__pycache__", "node_modules", ".git")):
                continue
            if p.suffix.lower() not in (".py", ".ts", ".tsx", ".css", ".md", ".json"):
                continue
            try:
                st = p.stat()
                fps[p.relative_to(root).as_posix()] = [int(st.st_mtime_ns), int(st.st_size)]
            except OSError:
                continue
    return fps


def _extract_api_routes(root: Path) -> list[dict[str, str]]:
    routes: list[dict[str, str]] = []
    rx = re.compile(r"@app\.(get|post|put|delete|websocket)\(\s*['\"]([^'\"]+)['\"]")
    for rel in ("dashboard/server.py", "core/ayat_intelligence.py", "core/plugin_center.py"):
        p = root / rel
        if not p.is_file():
            continue
        txt = p.read_text(encoding="utf-8", errors="replace")
        for method, path in rx.findall(txt):
            routes.append({"method": method.upper(), "path": path, "source": rel})
    return routes


def _extract_sqlite_tables() -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    ddir = data_dir()
    for name in ("ayat_os.db", "ayat_logs.db"):
        p = ddir / "memory" / name
        if not p.is_file():
            continue
        try:
            conn = sqlite3.connect(str(p))
            rows = conn.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name").fetchall()
            out[name] = [r[0] for r in rows]
            conn.close()
        except Exception:
            out[name] = []
    return out


def _git_recent(root: Path) -> dict[str, Any]:
    try:
        branch = subprocess.check_output(
            ["git", "-C", str(root), "rev-parse", "--abbrev-ref", "HEAD"],
            text=True, encoding="utf-8", errors="replace", timeout=4,
        ).strip()
        commits = subprocess.check_output(
            ["git", "-C", str(root), "log", "--oneline", "-8"],
            text=True, encoding="utf-8", errors="replace", timeout=4,
        ).splitlines()
        return {"branch": branch, "recent_commits": commits}
    except Exception as exc:
        return {"branch": "unknown", "recent_commits": [], "error": str(exc)}


def refresh_project_index(
    root: Path | None = None,
    *,
    index_path: Path | None = None,
    force: bool = False,
) -> dict[str, Any]:
    """Build or incrementally refresh the persistent project intelligence index."""
    repo = Path(root) if root is not None else app_dir()
    out_path = Path(index_path) if index_path is not None else _default_index_path()
    prev: dict[str, Any] = {}
    if out_path.is_file():
        try:
            prev = json.loads(out_path.read_text(encoding="utf-8"))
        except Exception:
            prev = {}

    cur_fps = _fingerprint_files(repo)
    prev_fps = prev.get("fingerprints") if isinstance(prev.get("fingerprints"), dict) else {}
    changed = [k for k, v in cur_fps.items() if prev_fps.get(k) != v]
    removed = [k for k in prev_fps if k not in cur_fps]

    if prev and not force and not changed and not removed:
        return {
            **prev,
            "incremental": True,
            "reindexed_files": 0,
            "unchanged_files": len(cur_fps),
            "cached": True,
        }

    from core.self_engineering import scan_repository

    scan = scan_repository(repo)
    ui_components = sorted(
        p.relative_to(repo).as_posix()
        for p in (repo / "dashboard/web/src").rglob("*.tsx")
    ) if (repo / "dashboard/web/src").exists() else []
    agents = sorted(p.stem for p in (repo / "agents").glob("*.md")) if (repo / "agents").exists() else []
    actions = sorted(p.stem for p in (repo / "actions").glob("*.py") if p.stem != "__init__") if (repo / "actions").exists() else []
    plugins = sorted(p.stem for p in (repo / "plugins").glob("*.py") if not p.stem.startswith("_")) if (repo / "plugins").exists() else []
    skills = sorted(p.stem for p in (repo / "skills").glob("*.json")) if (repo / "skills").exists() else []
    tests = sorted(p.name for p in (repo / "tools").glob("test_*.py")) if (repo / "tools").exists() else []
    docs = sorted(
        [p.name for p in repo.glob("*.md")] + [f"docs/{p.name}" for p in (repo / "docs").glob("*.md")]
    ) if (repo / "docs").exists() else []

    doc = {
        "ok": True,
        "updated_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "incremental": bool(prev),
        "cached": False,
        "reindexed_files": len(changed) + len(removed) if prev else len(cur_fps),
        "unchanged_files": max(0, len(cur_fps) - len(changed)) if prev else 0,
        "architecture_layers": [
            "Desktop Shell (PyQt6: main.py, ui.py, gui/)",
            "Web & Mobile Client (React 18 + R3F: dashboard/web/)",
            "Unified API Gateway & WebSockets (dashboard/server.py)",
            "Real-Time Event Bus (core/event_bus.py)",
            "AYAT Brain & Conversation (core/brain_orchestrator.py, core/conversation_engine.py)",
            "Voice & Companion (core/voice_router.py, core/voice_pipeline.py, core/emotion_engine.py)",
            "9-Layer Memory (core/memory_facade.py, memory/)",
            "Agents, Skills, Plugins & FastMCP (core/orin_control_plane.py, core/plugin_catalog.py, core/mcp/)",
            "Computer Use & Integrations (actions/, core/integrations/*)",
            "Self-Engineering & Evolve (core/self_engineering.py, core/project_index.py, core/evolve/)",
        ],
        "repository_scan": {
            "module_count": scan["module_count"],
            "edge_count": scan["edge_count"],
            "broken_imports": scan["broken_imports"],
            "optional_missing_imports": scan["optional_missing_imports"],
            "duplicate_stems": scan["duplicate_stems"],
            "disconnected_core_modules": scan["disconnected_core_modules"],
        },
        "api_routes": _extract_api_routes(repo),
        "sqlite_tables": _extract_sqlite_tables(),
        "ui_components": ui_components,
        "agents": agents,
        "actions": actions,
        "plugins": plugins,
        "skills": skills,
        "tests": tests,
        "docs": docs,
        "git": _git_recent(repo),
        "fingerprints": cur_fps,
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(doc, indent=2), encoding="utf-8")

    try:
        from core import event_bus
        event_bus.publish(
            "project_index.refreshed",
            "project_index",
            {"modules": scan["module_count"], "routes": len(doc["api_routes"]), "reindexed": doc["reindexed_files"]},
            action="refresh_project_index",
            status="COMPLETED",
            summary=f"Indexed {scan['module_count']} modules, {len(doc['api_routes'])} routes ({doc['reindexed_files']} changed)",
        )
    except Exception:
        pass
    return doc


def query_project_index(q: str = "", *, index_path: Path | None = None) -> dict[str, Any]:
    """Query cached or freshly built project intelligence index."""
    idx = refresh_project_index(index_path=index_path)
    ql = (q or "").strip().lower()
    if not ql:
        return idx
    matches = {
        "api_routes": [r for r in idx.get("api_routes", []) if ql in json.dumps(r).lower()],
        "ui_components": [u for u in idx.get("ui_components", []) if ql in u.lower()],
        "agents": [a for a in idx.get("agents", []) if ql in a.lower()],
        "actions": [a for a in idx.get("actions", []) if ql in a.lower()],
        "plugins": [p for p in idx.get("plugins", []) if ql in p.lower()],
        "skills": [s for s in idx.get("skills", []) if ql in s.lower()],
        "tests": [t for t in idx.get("tests", []) if ql in t.lower()],
        "docs": [d for d in idx.get("docs", []) if ql in d.lower()],
    }
    return {"ok": True, "query": q, "matches": matches}

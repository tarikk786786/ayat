"""core/capability_adapter.py — AYAT Universal GitHub Skill, Tool, API & MCP Adaptation Engine.

Discovers open-source capabilities on GitHub, inspects manifests/dependencies/licenses,
generates AYAT-compatible adapters across 8 capability types, tracks versions/rollbacks,
enforces approval before external dependency installation, and powers the Capability Center UI.
"""
from __future__ import annotations

import json
import os
import re
import sqlite3
import time
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

from core.paths import data_dir

BASE_DIR = data_dir()
DB_PATH = BASE_DIR / "memory" / "ayat_os.db"
ADAPTERS_DIR = BASE_DIR / "skills" / "adapters"

SUPPORTED_CAPABILITY_TYPES: tuple[str, ...] = (
    "skill",
    "mcp_server",
    "api",
    "python_pkg",
    "node_pkg",
    "automation",
    "hardware",
    "ai_agent",
)


def _ensure_tables() -> None:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        "CREATE TABLE IF NOT EXISTS capability_registry ("
        "cap_id TEXT PRIMARY KEY, name TEXT, repo_full_name TEXT, cap_type TEXT, "
        "install_method TEXT, dependencies_json TEXT, license TEXT, version TEXT, "
        "status TEXT, enabled INTEGER DEFAULT 1, adapter_path TEXT, previous_json TEXT, "
        "description TEXT, stars INTEGER DEFAULT 0, updated_at TEXT)"
    )
    conn.execute(
        "CREATE TABLE IF NOT EXISTS capability_logs ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT, cap_id TEXT, action TEXT, status TEXT, detail TEXT)"
    )
    conn.commit()
    conn.close()


def _log(cap_id: str, action: str, status: str, detail: str = "") -> None:
    _ensure_tables()
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        "INSERT INTO capability_logs (ts, cap_id, action, status, detail) VALUES (?,?,?,?,?)",
        (time.strftime("%Y-%m-%dT%H:%M:%S"), cap_id, action, status, detail[:300]),
    )
    conn.commit()
    conn.close()


def _gh_headers() -> dict[str, str]:
    h = {"Accept": "application/vnd.github+json", "User-Agent": "AYAT-AdapterEngine/1.0"}
    tok = os.getenv("GITHUB_TOKEN", "").strip()
    if tok:
        h["Authorization"] = f"Bearer {tok}"
    return h


def detect_repo_kind_and_install(files: list[str], description: str = "") -> dict[str, Any]:
    """Detect capability type, installation method, and dependencies from repo file listing."""
    fset = {f.lower() for f in files}
    dl = (description or "").lower()
    if "mcp.json" in fset or "mcp" in dl:
        cap_type = "mcp_server"
    elif "skill.md" in fset:
        cap_type = "skill"
    elif "pyproject.toml" in fset or "requirements.txt" in fset:
        cap_type = "python_pkg"
    elif "package.json" in fset:
        cap_type = "node_pkg"
    elif "openapi.yaml" in fset or "openapi.json" in fset or "swagger.json" in fset:
        cap_type = "api"
    else:
        cap_type = "automation"

    if "pyproject.toml" in fset or "requirements.txt" in fset:
        install = "pip / uv (sandboxed venv)"
    elif "package.json" in fset:
        install = "npm / node"
    elif "skill.md" in fset:
        install = "AYAT Skill Manifest"
    else:
        install = "GitHub Adapter Wrapper"

    return {"cap_type": cap_type, "install_method": install}


def discover_github_capabilities(query: str, limit: int = 8) -> dict[str, Any]:
    """Search GitHub repositories and inspect basic metadata into capability_registry (status=discovered)."""
    q = (query or "").strip()
    if not q:
        return {"ok": False, "error": "Empty query", "items": []}
    qs = urllib.parse.urlencode({"q": q, "sort": "stars", "order": "desc", "per_page": str(max(1, min(limit, 15)))})
    url = f"https://api.github.com/search/repositories?{qs}"
    try:
        req = urllib.request.Request(url, headers=_gh_headers())
        with urllib.request.urlopen(req, timeout=5.0) as resp:
            data = json.loads(resp.read().decode("utf-8", errors="ignore"))
        _ensure_tables()
        conn = sqlite3.connect(DB_PATH)
        now = time.strftime("%Y-%m-%dT%H:%M:%S")
        out = []
        for item in data.get("items", []):
            full = item.get("full_name", "")
            cap_id = re.sub(r"[^a-z0-9_]+", "_", full.lower()).strip("_")
            lang = (item.get("language") or "").lower()
            cap_type = "mcp_server" if "mcp" in full.lower() else ("python_pkg" if lang == "python" else ("node_pkg" if lang in ("typescript", "javascript") else "skill"))
            install = "pip / uv" if lang == "python" else ("npm" if lang in ("typescript", "javascript") else "adapter")
            lic = ((item.get("license") or {}).get("spdx_id") or "UNKNOWN")
            conn.execute(
                "INSERT OR IGNORE INTO capability_registry "
                "(cap_id, name, repo_full_name, cap_type, install_method, dependencies_json, license, version, status, enabled, adapter_path, previous_json, description, stars, updated_at) "
                "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (
                    cap_id, item.get("name", cap_id), full, cap_type, install, "[]", lic, "0.1.0",
                    "discovered", 0, "", "{}", (item.get("description") or "")[:240], int(item.get("stargazers_count", 0)), now,
                ),
            )
            out.append({
                "cap_id": cap_id, "name": item.get("name", cap_id), "repo_full_name": full,
                "cap_type": cap_type, "license": lic, "stars": int(item.get("stargazers_count", 0)),
                "status": "discovered",
            })
        conn.commit()
        conn.close()
        _log("github_search", "discover", "OK", f"q={q}, count={len(out)}")
        return {"ok": True, "items": out}
    except Exception as e:
        _log("github_search", "discover", "ERROR", str(e))
        return {"ok": False, "error": str(e), "items": []}


def adapt_capability(
    cap_id: str,
    *,
    name: str,
    purpose: str,
    cap_type: str = "skill",
    repo_full_name: str = "",
    dependencies: list[str] | None = None,
    license_id: str = "MIT",
    approved: bool = False,
) -> dict[str, Any]:
    """Generate a compatible AYAT adapter & skill entry, enforcing explicit approval for installs."""
    if dependencies and not approved:
        _log(cap_id, "adapt", "APPROVAL_REQUIRED", f"Dependencies require approval: {dependencies}")
        return {
            "ok": False,
            "status": "APPROVAL_REQUIRED",
            "message": "Explicit user approval is required before installing external package dependencies.",
        }
    from core.capability_factory import create_skill

    ctype = cap_type if cap_type in SUPPORTED_CAPABILITY_TYPES else "skill"
    skill_res = create_skill(
        name=name,
        purpose=purpose,
        category=f"Adapted:{ctype}",
        permissions=["read"],
        dependencies=dependencies or [],
        instructions=f"Adapted capability ({ctype}) from {repo_full_name or 'local'}.",
    )
    ADAPTERS_DIR.mkdir(parents=True, exist_ok=True)
    adapter_file = ADAPTERS_DIR / f"{skill_res['slug']}_adapter.json"
    adapter_payload = {
        "cap_id": cap_id,
        "skill_id": skill_res["slug"],
        "cap_type": ctype,
        "repo_full_name": repo_full_name,
        "license": license_id,
        "dependencies": dependencies or [],
        "version": skill_res["version"],
    }
    adapter_file.write_text(json.dumps(adapter_payload, indent=2), encoding="utf-8")

    _ensure_tables()
    conn = sqlite3.connect(DB_PATH)
    prev = conn.execute("SELECT version, status FROM capability_registry WHERE cap_id=?", (cap_id,)).fetchone()
    prev_json = json.dumps({"version": prev[0], "status": prev[1]}) if prev else "{}"
    now = time.strftime("%Y-%m-%dT%H:%M:%S")
    conn.execute(
        "INSERT OR REPLACE INTO capability_registry "
        "(cap_id, name, repo_full_name, cap_type, install_method, dependencies_json, license, version, status, enabled, adapter_path, previous_json, description, stars, updated_at) "
        "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (
            cap_id, name, repo_full_name, ctype, "AYAT Adapter", json.dumps(dependencies or []),
            license_id, skill_res["version"], "installed", 1, str(adapter_file), prev_json,
            purpose[:240], 0, now,
        ),
    )
    conn.commit()
    conn.close()
    _log(cap_id, "adapt", "OK", f"version={skill_res['version']}, type={ctype}")
    return {"ok": True, "cap_id": cap_id, "status": "installed", "version": skill_res["version"], "adapter_path": str(adapter_file)}


def toggle_capability(cap_id: str, enabled: bool) -> dict[str, Any]:
    _ensure_tables()
    conn = sqlite3.connect(DB_PATH)
    status = "running" if enabled else "disabled"
    conn.execute("UPDATE capability_registry SET enabled=?, status=?, updated_at=? WHERE cap_id=?", (1 if enabled else 0, status, time.strftime("%Y-%m-%dT%H:%M:%S"), cap_id))
    conn.commit()
    conn.close()
    _log(cap_id, "toggle", "OK", f"enabled={enabled}")
    return {"ok": True, "cap_id": cap_id, "enabled": enabled, "status": status}


def rollback_capability(cap_id: str) -> dict[str, Any]:
    _ensure_tables()
    conn = sqlite3.connect(DB_PATH)
    row = conn.execute("SELECT previous_json FROM capability_registry WHERE cap_id=?", (cap_id,)).fetchone()
    if not row:
        conn.close()
        return {"ok": False, "error": "Capability not found"}
    prev = json.loads(row[0] or "{}")
    ver = prev.get("version", "0.1.0")
    st = prev.get("status", "discovered")
    conn.execute("UPDATE capability_registry SET version=?, status=?, updated_at=? WHERE cap_id=?", (ver, st, time.strftime("%Y-%m-%dT%H:%M:%S"), cap_id))
    conn.commit()
    conn.close()
    _log(cap_id, "rollback", "OK", f"restored={ver}/{st}")
    return {"ok": True, "cap_id": cap_id, "version": ver, "status": st}


def run_capability_sandbox_test(cap_id: str) -> dict[str, Any]:
    """Validate an adapted capability's adapter JSON without executing untrusted code."""
    _ensure_tables()
    conn = sqlite3.connect(DB_PATH)
    row = conn.execute("SELECT adapter_path, name FROM capability_registry WHERE cap_id=?", (cap_id,)).fetchone()
    if not row:
        conn.close()
        return {"ok": False, "status": "failed", "error": "Capability not found"}
    ap = Path(row[0] or "")
    ok = ap.exists()
    if ok:
        try:
            data = json.loads(ap.read_text(encoding="utf-8"))
            ok = bool(data.get("skill_id") and data.get("version"))
        except Exception:
            ok = False
    new_status = "running" if ok else "failed"
    conn.execute("UPDATE capability_registry SET status=?, updated_at=? WHERE cap_id=?", (new_status, time.strftime("%Y-%m-%dT%H:%M:%S"), cap_id))
    conn.commit()
    conn.close()
    _log(cap_id, "sandbox_test", "OK" if ok else "ERROR", f"status={new_status}")
    from core.event_bus import publish
    publish("ayat.capability.tested", "capability_adapter", {"cap_id": cap_id, "status": new_status})
    return {"ok": ok, "cap_id": cap_id, "status": new_status}


def get_capability_center_state() -> dict[str, Any]:
    _ensure_tables()
    conn = sqlite3.connect(DB_PATH)
    rows = conn.execute(
        "SELECT cap_id, name, repo_full_name, cap_type, install_method, license, version, status, enabled, description, stars, updated_at "
        "FROM capability_registry ORDER BY updated_at DESC"
    ).fetchall()
    logs = conn.execute(
        "SELECT ts, cap_id, action, status, detail FROM capability_logs ORDER BY id DESC LIMIT 30"
    ).fetchall()
    conn.close()

    skills: list[dict[str, Any]] = []
    lifecycle_by_slug: dict[str, Any] = {}
    try:
        from core.capability_lifecycle import list_capabilities
        from core.skill_registry import list_skills

        lifecycle_by_slug = {c["slug"]: c for c in list_capabilities()}
        for skill in list_skills():
            slug = str(skill.get("name") or "")
            life = lifecycle_by_slug.get(slug) or {}
            skills.append(
                {
                    **skill,
                    "lifecycle_state": life.get("state") or "UNTRACKED",
                    "lifecycle_evidence": life.get("evidence") or {},
                }
            )
    except Exception as exc:
        skills = [{"name": "_error", "status": "ERROR", "purpose": str(exc)[:200]}]

    return {
        "ok": True,
        "types": SUPPORTED_CAPABILITY_TYPES,
        "items": [
            {
                "cap_id": r[0], "name": r[1], "repo_full_name": r[2], "cap_type": r[3],
                "install_method": r[4], "license": r[5], "version": r[6], "status": r[7],
                "enabled": bool(r[8]), "description": r[9], "stars": r[10], "updated_at": r[11],
            }
            for r in rows
        ],
        "skills": skills,
        "lifecycle": list(lifecycle_by_slug.values()),
        "logs": [
            {"ts": l[0], "cap_id": l[1], "action": l[2], "status": l[3], "detail": l[4]}
            for l in logs
        ],
        "note": "Skill Test runs an allowlisted smoke probe. Lifecycle HEALTH_CHECKED requires smoke_ok evidence.",
    }

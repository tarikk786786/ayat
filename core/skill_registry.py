"""core/skill_registry.py — AYAT Skill, Plugin & Action Discovery.

Reads structured skill manifests from skills/*.json, executable plugins from
plugins/*.py, and built-in actions from actions/*.py without executing untrusted code.
Created by Tarik Islam.
"""
from __future__ import annotations

import json
import platform
from pathlib import Path
from typing import Any

from core.paths import data_dir

BASE_DIR = data_dir()


def list_skills() -> list[dict[str, Any]]:
    """Discover structured skill manifests in skills/."""
    sdir = BASE_DIR / "skills"
    out: list[dict[str, Any]] = []
    if not sdir.exists():
        return out
    for f in sorted(sdir.glob("*.json")):
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
            deps = data.get("dependencies") or []
            missing = []
            for mod in deps:
                try:
                    __import__(mod)
                except Exception:
                    missing.append(mod)
            out.append({
                "name": data.get("name", f.stem),
                "category": data.get("category", "General"),
                "version": data.get("version", "1.0.0"),
                "purpose": data.get("purpose", ""),
                "permissions": ", ".join(data.get("permissions") or ["read"]),
                "os": ", ".join(data.get("os") or ["Windows", "macOS", "Linux"]),
                "status": "READY" if not missing else f"MISSING DEP ({', '.join(missing)})",
                "source": f"skills/{f.name}",
            })
        except Exception as e:
            out.append({
                "name": f.stem,
                "category": "Invalid",
                "version": "--",
                "purpose": str(e),
                "permissions": "--",
                "os": platform.system(),
                "status": "ERROR",
                "source": f"skills/{f.name}",
            })
    return out


def list_builtin_actions() -> list[str]:
    adir = BASE_DIR / "actions"
    if not adir.exists():
        return []
    return [f.stem for f in sorted(adir.glob("*.py")) if not f.name.startswith("_")]


def smoke_test_skill(slug: str) -> dict[str, Any]:
    """Honest skill smoke test: verify manifest + importable dependencies.

    Creating a skill manifest is not installing a runtime. This test never claims
    tool execution succeeded — only that the skill is loadable.
    """
    skills = list_skills()
    match = next((s for s in skills if s["name"] == slug or s["name"] == slug.replace("-", "_")), None)
    if match is None:
        # Also allow stem match against source filename.
        match = next((s for s in skills if s.get("source", "").endswith(f"{slug}.json")), None)
    if match is None:
        return {"ok": False, "status": "NOT_FOUND", "error": "Skill not found", "slug": slug}

    ready = str(match.get("status") or "") == "READY"
    skill_md = BASE_DIR / "skills" / slug / "SKILL.md"
    if not skill_md.exists():
        # Try name from manifest
        skill_md = BASE_DIR / "skills" / str(match.get("name")) / "SKILL.md"
    has_doc = skill_md.exists()
    return {
        "ok": ready and has_doc,
        "status": "READY" if ready and has_doc else ("MISSING_DOC" if ready else match.get("status")),
        "skill": match,
        "checked": {
            "dependencies_importable": ready,
            "skill_md_present": has_doc,
            "executes_tools": False,
            "note": "Manifest and dependency imports only — not a live tool invocation",
        },
    }

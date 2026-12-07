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

from gui.theme import BASE_DIR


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

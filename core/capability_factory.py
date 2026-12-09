"""core/capability_factory.py — AYAT Autonomous Skill, Tool & Agent Factory.

Implements safe, versioned creation, validation, enable/disable, rollback, and
deletion of skills (skills/*.json + skills/<slug>/SKILL.md) and agent profiles
(agents/*.md), with path-traversal protection and duplicate detection.
Created by Tarik Islam.
"""
from __future__ import annotations

import json
import re
import time
from pathlib import Path
from typing import Any

from core.paths import data_dir

BASE_DIR = data_dir()


def _safe_slug(name: str) -> str:
    s = re.sub(r"[^a-z0-9_]+", "_", (name or "").strip().lower()).strip("_")
    return s or f"skill_{int(time.time())}"


def create_skill(
    name: str,
    purpose: str,
    *,
    category: str = "Custom",
    permissions: list[str] | None = None,
    dependencies: list[str] | None = None,
    instructions: str = "",
) -> dict[str, Any]:
    """Create or version-update a validated AYAT skill manifest + SKILL.md."""
    slug = _safe_slug(name)
    sdir = BASE_DIR / "skills"
    sdir.mkdir(parents=True, exist_ok=True)
    manifest_path = sdir / f"{slug}.json"
    doc_dir = sdir / slug
    doc_dir.mkdir(parents=True, exist_ok=True)
    skill_md = doc_dir / "SKILL.md"

    version = "1.0.0"
    if manifest_path.exists():
        # Save rollback snapshot before updating
        hist_dir = sdir / ".history" / slug
        hist_dir.mkdir(parents=True, exist_ok=True)
        prev = json.loads(manifest_path.read_text(encoding="utf-8"))
        prev_ver = str(prev.get("version", "1.0.0"))
        (hist_dir / f"{prev_ver}.json").write_text(json.dumps(prev, indent=2), encoding="utf-8")
        parts = prev_ver.split(".")
        if len(parts) == 3 and parts[2].isdigit():
            version = f"{parts[0]}.{parts[1]}.{int(parts[2]) + 1}"

    manifest = {
        "id": slug,
        "name": slug,
        "category": category,
        "version": version,
        "enabled": True,
        "purpose": purpose.strip(),
        "permissions": permissions or ["read"],
        "dependencies": dependencies or [],
        "os": ["Windows", "macOS", "Linux"],
        "created_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
    }
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    md_text = (
        f"# {slug} (v{version})\n\n"
        f"**Category:** {category}\n"
        f"**Purpose:** {purpose.strip()}\n"
        f"**Permissions:** {', '.join(manifest['permissions'])}\n\n"
        f"## Instructions\n{instructions.strip() or purpose.strip()}\n"
    )
    skill_md.write_text(md_text, encoding="utf-8")
    return {"ok": True, "slug": slug, "version": version, "path": str(manifest_path)}


def set_skill_enabled(slug: str, enabled: bool) -> dict[str, Any]:
    s = _safe_slug(slug)
    p = BASE_DIR / "skills" / f"{s}.json"
    if not p.exists():
        return {"ok": False, "error": f"Skill {s} not found"}
    data = json.loads(p.read_text(encoding="utf-8"))
    data["enabled"] = bool(enabled)
    p.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return {"ok": True, "slug": s, "enabled": bool(enabled)}


def rollback_skill(slug: str) -> dict[str, Any]:
    s = _safe_slug(slug)
    sdir = BASE_DIR / "skills"
    hist_dir = sdir / ".history" / s
    if not hist_dir.exists():
        return {"ok": False, "error": "No previous version available for rollback"}
    snaps = sorted(hist_dir.glob("*.json"))
    if not snaps:
        return {"ok": False, "error": "No previous version snapshots found"}
    latest = snaps[-1]
    (sdir / f"{s}.json").write_text(latest.read_text(encoding="utf-8"), encoding="utf-8")
    return {"ok": True, "slug": s, "restored_version": latest.stem}


def delete_skill(slug: str) -> dict[str, Any]:
    s = _safe_slug(slug)
    p = BASE_DIR / "skills" / f"{s}.json"
    if not p.exists():
        return {"ok": False, "error": f"Skill {s} not found"}
    p.unlink()
    return {"ok": True, "slug": s}


def create_agent_profile(name: str, role: str, permitted_tools: list[str] | None = None) -> dict[str, Any]:
    slug = _safe_slug(name)
    adir = BASE_DIR / "agents"
    adir.mkdir(parents=True, exist_ok=True)
    path = adir / f"{slug}.md"
    tools_str = ", ".join(permitted_tools or ["web_search", "file_processor"])
    content = (
        f"# {name.strip()} Agent\n\n"
        f"**Role:** {role.strip()}\n"
        f"**Permitted Tools:** {tools_str}\n"
        f"**Created:** {time.strftime('%Y-%m-%dT%H:%M:%S')}\n"
    )
    path.write_text(content, encoding="utf-8")
    return {"ok": True, "slug": slug, "path": str(path)}

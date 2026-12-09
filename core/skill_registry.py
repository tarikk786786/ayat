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


def _load_manifest(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def list_skills() -> list[dict[str, Any]]:
    """Discover structured skill manifests in skills/."""
    sdir = BASE_DIR / "skills"
    out: list[dict[str, Any]] = []
    if not sdir.exists():
        return out
    for f in sorted(sdir.glob("*.json")):
        try:
            data = _load_manifest(f)
            deps = data.get("dependencies") or []
            missing = []
            for mod in deps:
                try:
                    __import__(mod)
                except Exception:
                    missing.append(mod)
            from core.skill_smoke import resolve_smoke_spec

            out.append({
                "name": data.get("name", f.stem),
                "category": data.get("category", "General"),
                "version": data.get("version", "1.0.0"),
                "purpose": data.get("purpose", ""),
                "permissions": ", ".join(data.get("permissions") or ["read"]),
                "os": ", ".join(data.get("os") or ["Windows", "macOS", "Linux"]),
                "status": "READY" if not missing else f"MISSING DEP ({', '.join(missing)})",
                "source": f"skills/{f.name}",
                "has_smoke": resolve_smoke_spec(str(data.get("name") or f.stem), data) is not None,
                "enabled": bool(data.get("enabled", True)),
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
                "has_smoke": False,
                "enabled": False,
            })
    return out


def list_builtin_actions() -> list[str]:
    adir = BASE_DIR / "actions"
    if not adir.exists():
        return []
    return [f.stem for f in sorted(adir.glob("*.py")) if not f.name.startswith("_")]


def _manifest_for_slug(slug: str) -> tuple[dict[str, Any] | None, Path | None, dict[str, Any] | None]:
    """Return (list_skills match, manifest path, raw manifest dict)."""
    skills = list_skills()
    match = next((s for s in skills if s["name"] == slug or s["name"] == slug.replace("-", "_")), None)
    if match is None:
        match = next((s for s in skills if s.get("source", "").endswith(f"{slug}.json")), None)
    if match is None:
        return None, None, None
    source = str(match.get("source") or "")
    path = BASE_DIR / source if source.startswith("skills/") else BASE_DIR / "skills" / f"{slug}.json"
    if not path.exists():
        # Fall back to name.json
        path = BASE_DIR / "skills" / f"{match['name']}.json"
    raw = None
    if path.exists():
        try:
            raw = _load_manifest(path)
        except Exception:
            raw = None
    return match, path, raw


def smoke_test_skill(slug: str, *, update_lifecycle: bool = True) -> dict[str, Any]:
    """Run a real smoke probe when one is declared / built-in.

    Manifest + dependency checks still run first. CONNECTED-style claims
    (executes_tools=True / SMOKE_PASSED) require a successful probe call.
    Skills without a probe return NO_RUNTIME — loadable ≠ tested.
    """
    from core.skill_smoke import resolve_smoke_spec, run_smoke_probe

    match, _path, raw = _manifest_for_slug(slug)
    if match is None:
        return {"ok": False, "status": "NOT_FOUND", "error": "Skill not found", "slug": slug}

    ready = str(match.get("status") or "") == "READY"
    skill_md = BASE_DIR / "skills" / slug / "SKILL.md"
    if not skill_md.exists():
        skill_md = BASE_DIR / "skills" / str(match.get("name")) / "SKILL.md"
    has_doc = skill_md.exists()

    base_checked = {
        "dependencies_importable": ready,
        "skill_md_present": has_doc,
        "executes_tools": False,
    }

    if not ready:
        result = {
            "ok": False,
            "status": match.get("status"),
            "skill": match,
            "checked": {
                **base_checked,
                "note": "Dependencies missing — smoke invoke skipped",
            },
        }
        return result

    spec = resolve_smoke_spec(str(match.get("name") or slug), raw)
    if spec is None:
        result = {
            "ok": False,
            "status": "NO_RUNTIME",
            "skill": match,
            "checked": {
                **base_checked,
                "smoke": None,
                "note": "No smoke probe declared — test cannot claim execution",
            },
        }
        return result

    probe = run_smoke_probe(spec)
    if not probe.get("ok"):
        result = {
            "ok": False,
            "status": "SMOKE_FAILED",
            "skill": match,
            "error": probe.get("error"),
            "checked": {
                **base_checked,
                "executes_tools": False,
                "smoke": probe,
                "note": "Smoke probe ran and failed",
            },
        }
    else:
        result = {
            "ok": True,
            "status": "SMOKE_PASSED",
            "skill": match,
            "checked": {
                **base_checked,
                "executes_tools": True,
                "skill_md_present": has_doc,
                "smoke": probe,
                "note": "Smoke probe invoked successfully",
            },
        }
        if not has_doc:
            result["checked"]["note"] += " (SKILL.md missing — documented separately)"

    if update_lifecycle:
        try:
            from core.capability_lifecycle import record_smoke_health

            life = record_smoke_health(str(match.get("name") or slug), result)
            result["lifecycle"] = {
                "ok": life.get("ok"),
                "state": life.get("state"),
                "error": life.get("error"),
            }
        except Exception as exc:
            result["lifecycle"] = {"ok": False, "error": str(exc)[:200]}

    return result

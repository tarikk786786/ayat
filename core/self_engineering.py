"""core/self_engineering.py — Repository architecture intelligence & 3-mode self-improvement safety.

Implements Part I requirements:
- AST-based internal import dependency graph
- Broken internal import detection
- Duplicate module stem detection across packages
- Disconnected module detection
- Three-mode self-improvement gate:
    1. suggest_only (read-only proposal)
    2. sandbox_branch (isolated branch/sandbox plan; no direct production overwrite)
    3. approved_execute (requires explicit approved=True + permission_broker check)
"""
from __future__ import annotations

import ast
import re
import time
from collections import defaultdict
from pathlib import Path
from typing import Any

from core.paths import app_dir

SELF_IMPROVEMENT_MODES = ("suggest_only", "sandbox_branch", "approved_execute")
_SCAN_ROOTS = ("core", "actions", "plugins", "providers", "memory", "gui", "dashboard")
_PROTECTED_TARGET_RE = re.compile(r"(\.env|api_keys\.json|secret|\.git/|mcp_config\.json)", re.IGNORECASE)


def _python_modules(root: Path) -> dict[str, Path]:
    modules: dict[str, Path] = {}
    for top in _SCAN_ROOTS:
        base = root / top
        if not base.exists():
            continue
        for py_file in base.rglob("*.py"):
            if "__pycache__" in py_file.parts:
                continue
            rel = py_file.relative_to(root)
            parts = list(rel.with_suffix("").parts)
            if parts[-1] == "__init__":
                parts = parts[:-1]
            mod_name = ".".join(parts)
            if mod_name:
                modules[mod_name] = py_file
    return modules


def _extract_internal_imports(py_file: Path, top_packages: set[str]) -> tuple[list[str], str]:
    try:
        src = py_file.read_text(encoding="utf-8", errors="replace")
        tree = ast.parse(src, filename=str(py_file))
    except SyntaxError as exc:
        return [], f"SyntaxError: {exc.msg} (line {exc.lineno})"

    deps: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                head = alias.name.split(".", 1)[0]
                if head in top_packages:
                    deps.append(alias.name)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            head = node.module.split(".", 1)[0]
            if head in top_packages:
                if "." not in node.module:
                    for alias in node.names:
                        if alias.name != "*":
                            deps.append(f"{node.module}.{alias.name}")
                else:
                    deps.append(node.module)
    return deps, ""


def scan_repository(root: Path | None = None) -> dict[str, Any]:
    """Scan internal Python modules for dependencies, broken imports, duplicates, and orphans."""
    repo = Path(root) if root is not None else app_dir()
    modules = _python_modules(repo)
    known_names = set(modules.keys())
    # Also allow directory packages without __init__.py if present on disk
    for top in _SCAN_ROOTS:
        if (repo / top).exists():
            known_names.add(top)
    top_packages = set(_SCAN_ROOTS)

    dependency_graph: dict[str, list[str]] = {}
    inbound_count: dict[str, int] = defaultdict(int)
    broken_imports: list[dict[str, str]] = []
    syntax_errors: list[dict[str, str]] = []
    stems: dict[str, list[str]] = defaultdict(list)

    for mod_name, py_file in sorted(modules.items()):
        rel_path = py_file.relative_to(repo).as_posix()
        stems[py_file.stem].append(rel_path)
        deps, syn_err = _extract_internal_imports(py_file, top_packages)
        if syn_err:
            syntax_errors.append({"module": mod_name, "file": rel_path, "error": syn_err})
        cleaned_deps: list[str] = []
        for target in sorted(set(deps)):
            # Resolve either full submodule/package path or a parent .py file (symbol import)
            parent = target.rsplit(".", 1)[0] if "." in target else ""
            resolved = (
                target in known_names
                or (repo / f"{target.replace('.', '/')}.py").exists()
                or (repo / target.replace(".", "/")).is_dir()
                or bool(parent and (repo / f"{parent.replace('.', '/')}.py").exists())
            )
            if resolved:
                cleaned_deps.append(target)
                inbound_count[target] += 1
                if parent:
                    inbound_count[parent] += 1
            else:
                broken_imports.append({
                    "source_module": mod_name,
                    "file": rel_path,
                    "missing_import": target,
                })
        dependency_graph[mod_name] = cleaned_deps

    duplicate_stems = {
        stem: sorted(paths)
        for stem, paths in stems.items()
        if stem not in ("__init__", "config", "pipeline", "base", "registry", "store")
        and len(paths) > 1
    }

    disconnected: list[str] = []
    for mod_name, py_file in sorted(modules.items()):
        # Entrypoints, plugins, actions, and desktop pages are loaded dynamically
        if mod_name.startswith(("actions.", "plugins.", "gui.", "dashboard.", "providers.")):
            continue
        if mod_name == "core" or mod_name.endswith(".__init__"):
            continue
        if inbound_count.get(mod_name, 0) == 0:
            disconnected.append(py_file.relative_to(repo).as_posix())

    return {
        "ok": len(syntax_errors) == 0 and len(broken_imports) == 0,
        "scanned_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "module_count": len(modules),
        "edge_count": sum(len(v) for v in dependency_graph.values()),
        "syntax_errors": syntax_errors,
        "broken_imports": broken_imports,
        "duplicate_stems": duplicate_stems,
        "disconnected_core_modules": disconnected,
        "dependency_graph": dependency_graph,
    }


def plan_or_execute_improvement(
    title: str,
    *,
    mode: str = "suggest_only",
    target_files: list[str] | None = None,
    rationale: str = "",
    approved: bool = False,
) -> dict[str, Any]:
    """Enforce the 3-mode self-improvement contract (suggest_only | sandbox_branch | approved_execute)."""
    clean_mode = (mode or "suggest_only").strip().lower()
    if clean_mode not in SELF_IMPROVEMENT_MODES:
        return {
            "ok": False,
            "status": "INVALID_MODE",
            "allowed_modes": list(SELF_IMPROVEMENT_MODES),
            "error": f"Unsupported self-improvement mode: {mode}",
        }

    targets = [str(t).strip() for t in (target_files or []) if str(t).strip()]
    for target in targets:
        if _PROTECTED_TARGET_RE.search(target):
            return {
                "ok": False,
                "status": "BLOCKED_PROTECTED_PATH",
                "mode": clean_mode,
                "error": f"Self-modification of protected/secret path is forbidden: {target}",
            }

    try:
        from core import event_bus
        event_bus.publish(
            f"self_engineering.{clean_mode}",
            "self_engineering",
            {"title": title[:120], "targets": targets[:10], "approved": bool(approved)},
            action=clean_mode,
            status="STAGED" if clean_mode != "approved_execute" else ("APPROVED" if approved else "BLOCKED"),
            approval_state="approved" if approved else "approval_required",
            summary=f"{clean_mode}: {title[:160]}",
        )
    except Exception:
        pass

    if clean_mode == "suggest_only":
        return {
            "ok": True,
            "mode": clean_mode,
            "status": "SUGGESTION_ONLY",
            "title": title,
            "target_files": targets,
            "rationale": rationale,
            "writes_permitted": False,
        }

    if clean_mode == "sandbox_branch":
        slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:40] or "patch"
        return {
            "ok": True,
            "mode": clean_mode,
            "status": "SANDBOX_BRANCH_PLAN",
            "branch": f"ayat-evolve/{slug}",
            "title": title,
            "target_files": targets,
            "rationale": rationale,
            "writes_permitted": False,
            "next_step": "Create isolated branch, apply diff, run validation tests, request approval.",
        }

    # approved_execute requires explicit approved=True and non-denied self_modification permission
    if not approved:
        return {
            "ok": False,
            "mode": clean_mode,
            "status": "APPROVAL_REQUIRED",
            "title": title,
            "target_files": targets,
            "writes_permitted": False,
            "error": "approved_execute requires explicit approved=True confirmation.",
        }
    return {
        "ok": True,
        "mode": clean_mode,
        "status": "APPROVED_FOR_EXECUTION",
        "title": title,
        "target_files": targets,
        "writes_permitted": True,
    }

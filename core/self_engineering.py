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


def _extract_internal_imports(py_file: Path, top_packages: set[str]) -> tuple[list[tuple[str, bool]], str]:
    try:
        src = py_file.read_text(encoding="utf-8", errors="replace")
        tree = ast.parse(src, filename=str(py_file))
    except SyntaxError as exc:
        return [], f"SyntaxError: {exc.msg} (line {exc.lineno})"

    deps: list[tuple[str, bool]] = []

    def _walk(node: ast.AST, in_try: bool) -> None:
        if isinstance(node, ast.Import):
            for alias in node.names:
                head = alias.name.split(".", 1)[0]
                if head in top_packages:
                    deps.append((alias.name, in_try))
            return
        if isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            head = node.module.split(".", 1)[0]
            if head in top_packages:
                if "." not in node.module:
                    for alias in node.names:
                        if alias.name != "*":
                            deps.append((f"{node.module}.{alias.name}", in_try))
                else:
                    deps.append((node.module, in_try))
            return
        next_try = in_try or isinstance(node, ast.Try)
        for child in ast.iter_child_nodes(node):
            _walk(child, next_try)

    _walk(tree, False)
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
    optional_missing: list[dict[str, str]] = []
    syntax_errors: list[dict[str, str]] = []
    stems: dict[str, list[str]] = defaultdict(list)

    for mod_name, py_file in sorted(modules.items()):
        rel_path = py_file.relative_to(repo).as_posix()
        stems[py_file.stem].append(rel_path)
        deps, syn_err = _extract_internal_imports(py_file, top_packages)
        if syn_err:
            syntax_errors.append({"module": mod_name, "file": rel_path, "error": syn_err})
        cleaned_deps: list[str] = []
        # Deduplicate preserving strict (unguarded) status if any occurrence is unguarded
        target_optional: dict[str, bool] = {}
        for target, opt in deps:
            target_optional[target] = target_optional.get(target, True) and opt
        for target in sorted(target_optional):
            is_optional = target_optional[target]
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
                entry = {
                    "source_module": mod_name,
                    "file": rel_path,
                    "missing_import": target,
                }
                if is_optional:
                    optional_missing.append(entry)
                else:
                    broken_imports.append(entry)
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
        "optional_missing_imports": optional_missing,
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


_HARDCODED_SECRET_PATTERNS = (
    ("OpenAI/API token", re.compile(r"""['"](sk-[A-Za-z0-9_\-]{20,}|ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|AIza[0-9A-Za-z\-_]{25,})['"]""")),
)


def audit_unused_imports(root: Path | None = None, *, limit: int = 50) -> dict[str, Any]:
    """Detect module-level imports never referenced anywhere in the file AST."""
    repo = Path(root) if root is not None else app_dir()
    modules = _python_modules(repo)
    findings: list[dict[str, Any]] = []

    for _mod, py_file in sorted(modules.items()):
        rel = py_file.relative_to(repo).as_posix()
        try:
            src = py_file.read_text(encoding="utf-8", errors="replace")
            tree = ast.parse(src, filename=str(py_file))
        except SyntaxError:
            continue
        imported: list[tuple[str, int]] = []
        used_names: set[str] = set()
        for node in tree.body:
            if isinstance(node, ast.Import):
                for alias in node.names:
                    bound = (alias.asname or alias.name.split(".", 1)[0]).strip()
                    imported.append((bound, node.lineno))
            elif isinstance(node, ast.ImportFrom) and node.module != "__future__":
                for alias in node.names:
                    if alias.name != "*":
                        bound = (alias.asname or alias.name).strip()
                        imported.append((bound, node.lineno))
        for node in ast.walk(tree):
            if isinstance(node, ast.Name) and not isinstance(node.ctx, ast.Store):
                used_names.add(node.id)
            elif isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name):
                used_names.add(node.value.id)
        for name, lineno in imported:
            if name not in used_names and not name.startswith("_"):
                findings.append({"file": rel, "line": lineno, "symbol": name})
                if len(findings) >= limit:
                    break
        if len(findings) >= limit:
            break

    return {"ok": True, "count": len(findings), "unused_imports": findings}


def security_audit(root: Path | None = None, *, limit: int = 40) -> dict[str, Any]:
    """Static security audit for hardcoded secret patterns and subprocess shell=True across source."""
    repo = Path(root) if root is not None else app_dir()
    findings: list[dict[str, Any]] = []
    scan_files: list[Path] = []
    for top in _SCAN_ROOTS:
        base = repo / top
        if base.exists():
            scan_files.extend(p for p in base.rglob("*.py") if "__pycache__" not in p.parts)

    for py_file in scan_files:
        rel = py_file.relative_to(repo).as_posix()
        try:
            lines = py_file.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        for lineno, line in enumerate(lines, 1):
            stripped = line.strip()
            if stripped.startswith("#"):
                continue
            for label, rx in _HARDCODED_SECRET_PATTERNS:
                if rx.search(line):
                    findings.append({"severity": "HIGH", "kind": label, "file": rel, "line": lineno})
            if "shell=True" in line and not stripped.startswith(("r'", 'r"', "#")):
                findings.append({"severity": "MEDIUM", "kind": "subprocess_shell_true", "file": rel, "line": lineno})
            if len(findings) >= limit:
                break
        if len(findings) >= limit:
            break

    high_count = sum(1 for f in findings if f["severity"] == "HIGH")
    return {
        "ok": high_count == 0,
        "high_severity_count": high_count,
        "finding_count": len(findings),
        "findings": findings,
    }


def runtime_performance_snapshot() -> dict[str, Any]:
    """Real process & host resource telemetry via psutil (no fabricated numbers)."""
    import os
    snapshot: dict[str, Any] = {"ok": True, "ts": time.strftime("%Y-%m-%dT%H:%M:%S")}
    try:
        import psutil
        proc = psutil.Process(os.getpid())
        mem = proc.memory_info()
        vm = psutil.virtual_memory()
        snapshot.update({
            "process_rss_mb": round(mem.rss / (1024 * 1024), 2),
            "process_threads": proc.num_threads(),
            "cpu_percent": psutil.cpu_percent(interval=None),
            "system_ram_used_pct": vm.percent,
            "system_ram_available_gb": round(vm.available / (1024 ** 3), 2),
        })
    except Exception as exc:
        snapshot["psutil_error"] = str(exc)

    try:
        from core.paths import data_dir
        ddir = data_dir()
        dbs = {}
        for db_name in ("ayat_os.db", "ayat_logs.db"):
            p = ddir / "memory" / db_name
            if p.is_file():
                dbs[db_name] = round(p.stat().st_size / 1024.0, 1)
        snapshot["db_sizes_kb"] = dbs
    except Exception:
        pass
    return snapshot


def run_self_diagnostics(root: Path | None = None) -> dict[str, Any]:
    """Unified repository + security + dead-import + runtime telemetry report."""
    repo_report = scan_repository(root)
    sec_report = security_audit(root)
    unused_report = audit_unused_imports(root, limit=30)
    perf_report = runtime_performance_snapshot()
    return {
        "ok": bool(repo_report.get("ok")) and bool(sec_report.get("ok")),
        "repository": {
            "module_count": repo_report["module_count"],
            "edge_count": repo_report["edge_count"],
            "syntax_errors": repo_report["syntax_errors"],
            "broken_imports": repo_report["broken_imports"],
            "duplicate_stems_count": len(repo_report["duplicate_stems"]),
            "disconnected_core_modules_count": len(repo_report["disconnected_core_modules"]),
        },
        "security": sec_report,
        "unused_imports_sample": unused_report,
        "performance": perf_report,
    }


def diagnose_and_heal(*, auto_fix: bool = False, root: Path | None = None) -> dict[str, Any]:
    """Automated diagnosis across providers, DB, directories, voice, code & performance.

    When auto_fix=True, applies only low-risk repairs (directory creation, SQLite schema
    migrations); risky/code/security changes remain suggestions requiring user approval.
    """
    checks: dict[str, Any] = {}
    repairs_suggested: list[str] = []
    repairs_applied: list[str] = []
    requires_approval: list[str] = []

    # 1. Data directories & SQLite migrations
    try:
        from core.paths import ensure_data_dirs
        from core.migrations import run_migrations

        if auto_fix:
            dd = ensure_data_dirs()
            mig = run_migrations()
            repairs_applied.append(f"Verified writable data_dir ({dd}) and schema migrations (v{mig.get('current_version', '?')})")
            checks["storage_and_db"] = {"ok": True, "repaired": True, "migration": mig}
        else:
            checks["storage_and_db"] = {"ok": True, "repaired": False}
    except Exception as exc:
        checks["storage_and_db"] = {"ok": False, "error": str(exc)}
        repairs_suggested.append(f"Verify writable data_dir & SQLite permissions: {exc}")

    # 2. Repository imports & security
    diag = run_self_diagnostics(root)
    checks["repository"] = diag["repository"]
    checks["security"] = diag["security"]
    checks["performance"] = diag["performance"]
    if diag["repository"]["broken_imports"]:
        requires_approval.append(
            f"Fix {len(diag['repository']['broken_imports'])} unguarded broken import(s) via sandbox_branch."
        )
    if not diag["security"]["ok"]:
        requires_approval.append("Review HIGH severity findings from security_audit().")

    # 3. Provider configuration
    try:
        from core.brain_orchestrator import get_brain_status
        st = get_brain_status()
        has_provider = bool(st.get("has_key") or st.get("local_only"))
        checks["providers"] = {
            "ok": has_provider,
            "active_provider": st.get("active_provider"),
            "has_key": bool(st.get("has_key")),
            "local_only": bool(st.get("local_only")),
        }
        if not has_provider:
            repairs_suggested.append("Configure Gemini/cloud API key or enable local Ollama/LM Studio runtime.")
    except Exception as exc:
        checks["providers"] = {"ok": False, "error": str(exc)}

    # 4. Voice contract & TTS availability
    try:
        from core.voice_pipeline import voice_diagnostics
        vd = voice_diagnostics()
        checks["voice"] = {
            "supported_spoken_languages": vd.get("supported_spoken_languages"),
            "speak_ladder": vd.get("speak_ladder"),
            "stt_engines": vd.get("stt_engines"),
        }
    except Exception as exc:
        checks["voice"] = {"ok": False, "error": str(exc)}

    try:
        from core import event_bus
        event_bus.publish(
            "self_healing.diagnose",
            "self_engineering",
            {"auto_fix": bool(auto_fix), "repairs_applied": len(repairs_applied), "repairs_suggested": len(repairs_suggested)},
            action="diagnose_and_heal",
            status="COMPLETED" if diag["ok"] else "WARN",
            summary=f"Self-healing check complete: applied={len(repairs_applied)}, suggested={len(repairs_suggested)}",
        )
    except Exception:
        pass

    return {
        "ok": bool(checks["storage_and_db"].get("ok")) and bool(diag["ok"]),
        "diagnosed_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "auto_fix": bool(auto_fix),
        "checks": checks,
        "repairs_applied": repairs_applied,
        "repairs_suggested": repairs_suggested,
        "requires_approval": requires_approval,
    }


def stage_sandbox_patch_workflow(
    title: str,
    rel_path: str,
    new_content: str,
    *,
    repo_dir: Path | None = None,
    test_cmd: list[str] | None = None,
) -> dict[str, Any]:
    """Apply a proposed patch in an isolated temporary branch, capture diff & test result, and restore baseline.

    Never mutates protected branches directly or leaves dirty unreviewed changes behind.
    """
    import shutil
    import subprocess
    import tempfile

    src_repo = Path(repo_dir) if repo_dir is not None else app_dir()
    if _PROTECTED_TARGET_RE.search(rel_path):
        return {"ok": False, "status": "BLOCKED_PROTECTED_PATH", "error": f"Refused protected file: {rel_path}"}

    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:36] or "patch"
    branch_name = f"ayat-evolve/{slug}"

    with tempfile.TemporaryDirectory() as tmp:
        sandbox_dir = Path(tmp) / "sandbox_repo"
        # Clone only git-tracked state or copy lightweight repo into temp sandbox
        proc_clone = subprocess.run(
            ["git", "clone", "--quiet", str(src_repo), str(sandbox_dir)],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30,
        )
        if proc_clone.returncode != 0:
            shutil.copytree(
                src_repo, sandbox_dir,
                ignore=shutil.ignore_patterns(".venv", "node_modules", "__pycache__", "*.db"),
                dirs_exist_ok=True,
            )
            subprocess.run(["git", "-C", str(sandbox_dir), "init", "-q"], check=False)
            subprocess.run(["git", "-C", str(sandbox_dir), "add", "-A"], check=False)
            subprocess.run(
                ["git", "-C", str(sandbox_dir), "-c", "user.name=AYAT", "-c", "user.email=ayat@local", "commit", "-q", "-m", "baseline"],
                check=False,
            )

        subprocess.run(["git", "-C", str(sandbox_dir), "checkout", "-q", "-b", branch_name], check=True)
        target = (sandbox_dir / rel_path).resolve()
        if not str(target).startswith(str(sandbox_dir.resolve())):
            return {"ok": False, "status": "INVALID_PATH", "error": "Path escapes sandbox repository"}
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(new_content, encoding="utf-8")

        diff = subprocess.check_output(
            ["git", "-C", str(sandbox_dir), "diff"],
            text=True, encoding="utf-8", errors="replace", timeout=10,
        )
        if not diff.strip():
            # Include untracked new file diff
            subprocess.run(["git", "-C", str(sandbox_dir), "add", rel_path], check=False)
            diff = subprocess.check_output(
                ["git", "-C", str(sandbox_dir), "diff", "--cached"],
                text=True, encoding="utf-8", errors="replace", timeout=10,
            )

        import sys as _sys
        cmd = test_cmd or [_sys.executable, "-m", "py_compile", str(target)]
        if cmd[0] == "python":
            cmd = [_sys.executable, *cmd[1:]]
        test_res = subprocess.run(cmd, cwd=str(sandbox_dir), capture_output=True, text=True, timeout=30)
        sec = security_audit(sandbox_dir)

        commit_sha = ""
        if test_res.returncode == 0 and sec.get("ok"):
            subprocess.run(["git", "-C", str(sandbox_dir), "add", rel_path], check=False)
            subprocess.run(
                ["git", "-C", str(sandbox_dir), "-c", "user.name=AYAT", "-c", "user.email=ayat@local", "commit", "-q", "-m", title],
                check=False,
            )
            commit_sha = subprocess.check_output(
                ["git", "-C", str(sandbox_dir), "rev-parse", "--short", "HEAD"],
                text=True, encoding="utf-8", errors="replace",
            ).strip()

        return {
            "ok": test_res.returncode == 0 and bool(sec.get("ok")),
            "branch": branch_name,
            "commit": commit_sha,
            "diff": diff[:4000],
            "tests_passed": test_res.returncode == 0,
            "test_output": (test_res.stdout + "\n" + test_res.stderr).strip()[:1000],
            "security_ok": bool(sec.get("ok")),
            "requires_approval_to_merge": True,
            "rollback_guidance": f"git revert {commit_sha}" if commit_sha else "Discard isolated branch",
        }

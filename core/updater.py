"""core/updater.py — Controlled version check, compatibility gate & rollback manager.

Never silently overwrites user configuration or mutates protected upstream remotes.
"""
from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any

from core.migrations import DB_PATH, run_migrations
from core.paths import app_dir


def current_version_info(root: Path | None = None) -> dict[str, Any]:
    repo = Path(root) if root is not None else app_dir()
    info: dict[str, Any] = {"ok": True, "repo": str(repo), "branch": "unknown", "commit": "unknown", "dirty": False}
    try:
        info["branch"] = subprocess.check_output(
            ["git", "-C", str(repo), "rev-parse", "--abbrev-ref", "HEAD"],
            text=True, encoding="utf-8", errors="replace", timeout=4,
        ).strip()
        info["commit"] = subprocess.check_output(
            ["git", "-C", str(repo), "rev-parse", "--short", "HEAD"],
            text=True, encoding="utf-8", errors="replace", timeout=4,
        ).strip()
        st = subprocess.check_output(
            ["git", "-C", str(repo), "status", "--porcelain"],
            text=True, encoding="utf-8", errors="replace", timeout=4,
        ).strip()
        info["dirty"] = bool(st)
    except Exception as exc:
        info["git_error"] = str(exc)
    return info


def check_for_updates(
    *,
    remote: str = "ayat",
    target_ref: str = "",
    root: Path | None = None,
    db_path: Path = DB_PATH,
) -> dict[str, Any]:
    """Inspect local version & optional remote comparison without mutating working files."""
    repo = Path(root) if root is not None else app_dir()
    cur = current_version_info(repo)
    mig = run_migrations(db_path)

    behind_commits: list[str] = []
    remote_ok = False
    remote_note = "Offline or local-only check"
    if target_ref:
        try:
            behind_commits = subprocess.check_output(
                ["git", "-C", str(repo), "log", "--oneline", f"HEAD..{target_ref}"],
                text=True, encoding="utf-8", errors="replace", timeout=5,
            ).splitlines()
            remote_ok = True
            remote_note = f"{len(behind_commits)} commit(s) available in {target_ref}"
        except Exception as exc:
            remote_note = f"Ref comparison skipped ({type(exc).__name__})"

    safe_to_update = not cur.get("dirty") and bool(mig.get("current_version"))
    return {
        "ok": True,
        "current": cur,
        "remote": remote,
        "remote_reachable": remote_ok,
        "update_available": len(behind_commits) > 0,
        "pending_commits": behind_commits[:20],
        "schema_version": mig.get("current_version"),
        "safe_to_apply": safe_to_update,
        "blockers": ["Working tree has local modifications; commit or stash first."] if cur.get("dirty") else [],
        "note": remote_note,
    }


def prepare_update_backup(*, db_path: Path = DB_PATH) -> dict[str, Any]:
    """Create validated DB pre-update backup and return rollback metadata (no plaintext secrets)."""
    from core.ayat_store import create_backup, validate_backup
    from core.paths import data_dir

    bdir = data_dir() / "memory" / "backups"
    bak = create_backup(db_path=db_path, backup_dir=bdir)
    if not bak.get("ok"):
        return {"ok": False, "error": "Pre-update DB backup failed"}
    val = validate_backup(bdir / bak["file"])
    cur = current_version_info()
    return {
        "ok": bool(val.get("ok")),
        "backup": bak,
        "validation": val,
        "rollback_commit": cur.get("commit"),
        "rollback_command": f"git checkout {cur.get('commit')}" if cur.get("commit") not in ("", "unknown") else "",
    }

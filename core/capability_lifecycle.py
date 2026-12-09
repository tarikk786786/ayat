"""core/capability_lifecycle.py — Phase D capability state machine.

Tracks evidence-backed transitions for skills / adapted capabilities.
Creating a manifest is DISCOVERED, not ENABLED. HEALTH_CHECKED requires a
passing smoke invoke. ENABLED requires an explicit enable transition.
"""
from __future__ import annotations

import json
import sqlite3
import time
import uuid
from pathlib import Path
from typing import Any

from core.paths import data_dir

DB_PATH = data_dir() / "memory" / "ayat_os.db"

STATES = (
    "DISCOVERED",
    "VERIFIED",
    "ANALYZED",
    "APPROVAL_REQUIRED",
    "INSTALLING",
    "INSTALLED",
    "HEALTH_CHECKED",
    "ENABLED",
    "DISABLED",
    "FAILED",
    "UPDATE_AVAILABLE",
    "ROLLBACK",
    "UNINSTALLED",
)

# Allowed edges. FAILED / DISABLED / UNINSTALLED are reachable from many states.
_TRANSITIONS: dict[str, frozenset[str]] = {
    "DISCOVERED": frozenset({"VERIFIED", "FAILED", "UNINSTALLED"}),
    "VERIFIED": frozenset({"ANALYZED", "FAILED", "UNINSTALLED"}),
    "ANALYZED": frozenset({"APPROVAL_REQUIRED", "INSTALLING", "FAILED", "UNINSTALLED"}),
    "APPROVAL_REQUIRED": frozenset({"INSTALLING", "FAILED", "UNINSTALLED", "DISABLED"}),
    "INSTALLING": frozenset({"INSTALLED", "FAILED"}),
    "INSTALLED": frozenset({"HEALTH_CHECKED", "FAILED", "UPDATE_AVAILABLE", "ROLLBACK", "UNINSTALLED", "DISABLED"}),
    "HEALTH_CHECKED": frozenset({"ENABLED", "DISABLED", "FAILED", "UPDATE_AVAILABLE", "ROLLBACK"}),
    "ENABLED": frozenset({"DISABLED", "UPDATE_AVAILABLE", "FAILED", "ROLLBACK", "HEALTH_CHECKED"}),
    "DISABLED": frozenset({"ENABLED", "HEALTH_CHECKED", "UNINSTALLED", "FAILED", "UPDATE_AVAILABLE"}),
    "FAILED": frozenset({"DISCOVERED", "VERIFIED", "INSTALLING", "ROLLBACK", "UNINSTALLED"}),
    "UPDATE_AVAILABLE": frozenset({"INSTALLING", "ROLLBACK", "DISABLED", "FAILED"}),
    "ROLLBACK": frozenset({"INSTALLED", "HEALTH_CHECKED", "FAILED", "UNINSTALLED"}),
    "UNINSTALLED": frozenset({"DISCOVERED"}),
}

# Transitions that require non-empty evidence payloads.
_EVIDENCE_REQUIRED = frozenset(
    {
        ("DISCOVERED", "VERIFIED"),
        ("VERIFIED", "ANALYZED"),
        ("INSTALLING", "INSTALLED"),
        ("INSTALLED", "HEALTH_CHECKED"),
        ("HEALTH_CHECKED", "ENABLED"),
        ("ENABLED", "DISABLED"),
        ("*", "FAILED"),
    }
)


def _conn(db_path: Path = DB_PATH) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS capability_lifecycle (
            id TEXT PRIMARY KEY,
            slug TEXT NOT NULL UNIQUE,
            kind TEXT NOT NULL DEFAULT 'skill',
            state TEXT NOT NULL,
            evidence_json TEXT NOT NULL DEFAULT '{}',
            history_json TEXT NOT NULL DEFAULT '[]',
            updated_at REAL NOT NULL,
            created_at REAL NOT NULL
        )
        """
    )
    conn.commit()
    return conn


def get_capability(slug: str, db_path: Path = DB_PATH) -> dict[str, Any] | None:
    conn = _conn(db_path)
    try:
        row = conn.execute(
            "SELECT * FROM capability_lifecycle WHERE slug = ?",
            (slug,),
        ).fetchone()
        if row is None:
            return None
        return _row_to_dict(row)
    finally:
        conn.close()


def list_capabilities(db_path: Path = DB_PATH) -> list[dict[str, Any]]:
    conn = _conn(db_path)
    try:
        rows = conn.execute(
            "SELECT * FROM capability_lifecycle ORDER BY updated_at DESC"
        ).fetchall()
        return [_row_to_dict(r) for r in rows]
    finally:
        conn.close()


def ensure_capability(
    slug: str,
    *,
    kind: str = "skill",
    initial_state: str = "DISCOVERED",
    evidence: dict[str, Any] | None = None,
    db_path: Path = DB_PATH,
) -> dict[str, Any]:
    """Create a lifecycle row if missing; return existing otherwise."""
    existing = get_capability(slug, db_path=db_path)
    if existing is not None:
        return existing
    if initial_state not in STATES:
        raise ValueError(f"Unknown state: {initial_state}")
    now = time.time()
    record = {
        "id": f"cap_{uuid.uuid4().hex[:12]}",
        "slug": slug,
        "kind": kind,
        "state": initial_state,
        "evidence": evidence or {},
        "history": [
            {
                "at": now,
                "from": None,
                "to": initial_state,
                "evidence": evidence or {},
            }
        ],
        "updated_at": now,
        "created_at": now,
    }
    conn = _conn(db_path)
    try:
        conn.execute(
            """
            INSERT INTO capability_lifecycle
            (id, slug, kind, state, evidence_json, history_json, updated_at, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                record["id"],
                record["slug"],
                record["kind"],
                record["state"],
                json.dumps(record["evidence"]),
                json.dumps(record["history"]),
                record["updated_at"],
                record["created_at"],
            ),
        )
        conn.commit()
    finally:
        conn.close()
    return record


def can_transition(from_state: str, to_state: str) -> bool:
    if to_state not in STATES:
        return False
    allowed = _TRANSITIONS.get(from_state, frozenset())
    return to_state in allowed


def transition(
    slug: str,
    to_state: str,
    *,
    evidence: dict[str, Any] | None = None,
    db_path: Path = DB_PATH,
) -> dict[str, Any]:
    """Move one capability to a new state when the edge + evidence allow it."""
    evidence = evidence or {}
    current = get_capability(slug, db_path=db_path)
    if current is None:
        return {"ok": False, "error": "Capability not found", "slug": slug}
    from_state = current["state"]
    if not can_transition(from_state, to_state):
        return {
            "ok": False,
            "error": f"Illegal transition {from_state} → {to_state}",
            "slug": slug,
            "state": from_state,
            "allowed": sorted(_TRANSITIONS.get(from_state, frozenset())),
        }
    needs_evidence = (
        (from_state, to_state) in _EVIDENCE_REQUIRED
        or ("*", to_state) in _EVIDENCE_REQUIRED
    )
    if needs_evidence and not evidence:
        return {
            "ok": False,
            "error": f"Transition {from_state} → {to_state} requires evidence",
            "slug": slug,
            "state": from_state,
        }
    # HEALTH_CHECKED specifically requires a passing smoke mark.
    if to_state == "HEALTH_CHECKED" and not evidence.get("smoke_ok"):
        return {
            "ok": False,
            "error": "HEALTH_CHECKED requires evidence.smoke_ok=true from a real smoke invoke",
            "slug": slug,
            "state": from_state,
        }

    now = time.time()
    history = list(current.get("history") or [])
    history.append({"at": now, "from": from_state, "to": to_state, "evidence": evidence})
    merged_evidence = {**(current.get("evidence") or {}), **evidence}

    conn = _conn(db_path)
    try:
        conn.execute(
            """
            UPDATE capability_lifecycle
            SET state = ?, evidence_json = ?, history_json = ?, updated_at = ?
            WHERE slug = ?
            """,
            (
                to_state,
                json.dumps(merged_evidence),
                json.dumps(history[-50:]),  # cap history growth
                now,
                slug,
            ),
        )
        conn.commit()
    finally:
        conn.close()

    return {
        "ok": True,
        "slug": slug,
        "from": from_state,
        "state": to_state,
        "evidence": merged_evidence,
    }


def record_smoke_health(
    slug: str,
    smoke_result: dict[str, Any],
    *,
    db_path: Path = DB_PATH,
) -> dict[str, Any]:
    """Advance INSTALLED → HEALTH_CHECKED (or mark FAILED) from a smoke result.

    Local skill manifests start as INSTALLED so a passing smoke can move them
    to HEALTH_CHECKED without inventing a remote install pipeline.
    """
    ensure_capability(slug, kind="skill", initial_state="INSTALLED", db_path=db_path)
    current = get_capability(slug, db_path=db_path)
    assert current is not None
    smoke_ok = bool(
        smoke_result.get("ok") and (smoke_result.get("checked") or {}).get("executes_tools")
    )
    evidence = {
        "smoke_ok": smoke_ok,
        "smoke_status": smoke_result.get("status"),
        "smoke_preview": (smoke_result.get("checked") or {}).get("smoke"),
        "error": smoke_result.get("error"),
    }

    if not smoke_ok:
        if can_transition(current["state"], "FAILED"):
            return transition(slug, "FAILED", evidence=evidence, db_path=db_path)
        return {
            "ok": False,
            "slug": slug,
            "state": current["state"],
            "error": "Smoke failed and FAILED transition is not legal from this state",
        }

    # Promote early lifecycle states to INSTALLED for on-disk local skills.
    promote = (
        ("VERIFIED", {"local_manifest": True}),
        ("ANALYZED", {"local_manifest": True}),
        ("INSTALLING", {"local_manifest": True}),
        ("INSTALLED", {"local_manifest": True, "install": "present_on_disk"}),
    )
    for step, ev in promote:
        current = get_capability(slug, db_path=db_path) or current
        if current["state"] == step:
            continue
        if can_transition(current["state"], step):
            moved = transition(slug, step, evidence=ev, db_path=db_path)
            if not moved.get("ok"):
                break

    current = get_capability(slug, db_path=db_path) or current
    if can_transition(current["state"], "HEALTH_CHECKED"):
        return transition(slug, "HEALTH_CHECKED", evidence=evidence, db_path=db_path)
    return {
        "ok": True,
        "slug": slug,
        "state": current["state"],
        "note": "Smoke passed; lifecycle already at or beyond HEALTH_CHECKED",
        "evidence": evidence,
    }


def _row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "slug": row["slug"],
        "kind": row["kind"],
        "state": row["state"],
        "evidence": json.loads(row["evidence_json"] or "{}"),
        "history": json.loads(row["history_json"] or "[]"),
        "updated_at": row["updated_at"],
        "created_at": row["created_at"],
    }

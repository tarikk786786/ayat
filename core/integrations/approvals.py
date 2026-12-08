"""Fail-closed approvals for sensitive Activepieces-backed actions."""
from __future__ import annotations

import json
import time
import uuid
from pathlib import Path
from typing import Any

from core.integrations.catalog import is_sensitive_tool, piece_by_id
from core.paths import data_dir

_PENDING_PATH = data_dir() / "memory" / "integration_approvals.json"


def _load() -> list[dict[str, Any]]:
    try:
        if _PENDING_PATH.exists():
            data = json.loads(_PENDING_PATH.read_text(encoding="utf-8"))
            if isinstance(data, list):
                return data
    except Exception:
        pass
    return []


def _save(rows: list[dict[str, Any]]) -> None:
    _PENDING_PATH.parent.mkdir(parents=True, exist_ok=True)
    tmp = _PENDING_PATH.with_suffix(".tmp")
    tmp.write_text(json.dumps(rows[-200:], indent=2), encoding="utf-8")
    tmp.replace(_PENDING_PATH)


def classify(piece_id: str, action: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    sensitive = is_sensitive_tool(action, piece_id)
    meta = piece_by_id(piece_id)
    level = 3 if sensitive else 1
    return {
        "piece_id": piece_id,
        "action": action,
        "sensitive": sensitive,
        "level": level,
        "requires_approval": sensitive,
        "piece": meta,
        "payload_keys": sorted((payload or {}).keys()),
    }


def request_approval(
    piece_id: str,
    action: str,
    payload: dict[str, Any] | None = None,
    *,
    reason: str = "",
    webhook_url: str = "",
) -> dict[str, Any]:
    decision = classify(piece_id, action, payload)
    if not decision["requires_approval"]:
        return {**decision, "status": "NOT_REQUIRED", "approval_id": ""}
    aid = f"iap_{uuid.uuid4().hex[:10]}"
    row = {
        "id": aid,
        "piece_id": piece_id,
        "action": action,
        "payload": payload or {},
        "webhook_url": webhook_url,
        "reason": reason or "Sensitive integration action",
        "status": "WAITING_APPROVAL",
        "created_at": time.time(),
        "resolved_at": 0.0,
    }
    rows = _load()
    rows.append(row)
    _save(rows)
    try:
        from core.integrations.audit import audit

        audit("integration.approval_required", {"id": aid, "piece_id": piece_id, "action": action})
    except Exception:
        pass
    return {**decision, "status": "WAITING_APPROVAL", "approval_id": aid, "request": row}


def list_pending(limit: int = 40) -> list[dict[str, Any]]:
    rows = [r for r in _load() if r.get("status") == "WAITING_APPROVAL"]
    rows.sort(key=lambda r: float(r.get("created_at") or 0), reverse=True)
    return rows[: max(1, min(limit, 100))]


def resolve(approval_id: str, *, approve: bool) -> dict[str, Any]:
    rows = _load()
    found = None
    for row in rows:
        if row.get("id") == approval_id:
            found = row
            break
    if not found:
        return {"ok": False, "error": "approval_not_found"}
    if found.get("status") != "WAITING_APPROVAL":
        return {"ok": False, "error": "already_resolved", "status": found.get("status")}
    found["status"] = "APPROVED" if approve else "DENIED"
    found["resolved_at"] = time.time()
    _save(rows)
    try:
        from core.integrations.audit import audit

        audit(
            "integration.approved" if approve else "integration.denied",
            {"id": approval_id, "piece_id": found.get("piece_id"), "action": found.get("action")},
        )
    except Exception:
        pass
    return {"ok": True, "approval": found}


def get_approval(approval_id: str) -> dict[str, Any] | None:
    for row in _load():
        if row.get("id") == approval_id:
            return row
    return None

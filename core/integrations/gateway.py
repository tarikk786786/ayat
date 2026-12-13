"""Activepieces Integrations Gateway — façade used by dashboard, plugin, brain."""
from __future__ import annotations

import hmac
import time
from typing import Any

from core.integrations import approvals, audit, config, http_client, mcp_bridge
from core.integrations.catalog import CURATED_PIECES, piece_by_id


def save_gateway_config(**kwargs: Any) -> dict[str, Any]:
    public = config.save_settings(**kwargs)
    audit.audit("integration.config_updated", {"enabled": public.get("enabled"), "base_url": public.get("base_url")})
    # Re-probe so MCP catalogue reflects new URL promptly when enabled.
    if public.get("enabled"):
        probe_and_sync()
    else:
        mcp_bridge.upsert_mcp_row(
            base_url=public["base_url"],
            mcp_path=public["mcp_path"],
            enabled=False,
            status="DISABLED",
        )
    return public


def get_gateway_status() -> dict[str, Any]:
    settings = config.get_settings()
    public = config.public_settings()
    if not settings.get("enabled"):
        return {
            **public,
            "status": "DISABLED",
            "health": {"ok": False, "reachable": False, "error": "gateway_disabled"},
            "mcp": {"status": "DISABLED"},
            "honesty": "Gateway disabled — no CONNECTED claim.",
        }
    surface = mcp_bridge.probe_mcp_surface(settings["base_url"], settings["mcp_path"])
    status = mcp_bridge.classify_status(
        enabled=True,
        health_ok=bool(surface["health"].get("ok")),
        oauth_ok=bool(surface["oauth_discovery"].get("ok")),
    )
    row = mcp_bridge.upsert_mcp_row(
        base_url=settings["base_url"],
        mcp_path=settings["mcp_path"],
        enabled=True,
        status=status,
    )
    return {
        **public,
        "status": status,
        "health": surface["health"],
        "oauth_discovery": {
            "ok": surface["oauth_discovery"].get("ok"),
            "url": surface["oauth_discovery"].get("url"),
            "status_code": surface["oauth_discovery"].get("status_code"),
            "error": surface["oauth_discovery"].get("error", ""),
        },
        "mcp": {
            "status": status,
            "urls": surface["urls"],
            "server": row,
            "note": surface["note"],
        },
        "honesty": surface["note"],
    }


def probe_and_sync() -> dict[str, Any]:
    result = get_gateway_status()
    audit.audit(
        "integration.probe",
        {"status": result.get("status"), "reachable": (result.get("health") or {}).get("reachable")},
    )
    return result


def _merge_catalog_with_connections(connections: list[dict[str, Any]]) -> list[dict[str, Any]]:
    by_piece: dict[str, list[dict[str, Any]]] = {}
    for c in connections:
        pname = str(c.get("piece_name") or "")
        by_piece.setdefault(pname, []).append(c)
    settings = config.get_settings()
    allowed = set(settings.get("allowed_pieces") or [])
    out = []
    for piece in CURATED_PIECES:
        if allowed and piece["id"] not in allowed and piece["piece_name"] not in allowed:
            continue
        matches = by_piece.get(piece["piece_name"], [])
        active = [m for m in matches if str(m.get("status") or "").upper() == "ACTIVE"]
        if active:
            conn_status = "ACTIVE"
        elif matches:
            conn_status = str(matches[0].get("status") or "UNKNOWN")
        else:
            conn_status = "NOT_CONNECTED_IN_ACTIVEPIECES"
        out.append(
            {
                **piece,
                "connection_status": conn_status,
                "connections": matches,
                "connect_url": config.public_settings().get("connect_ui_url"),
            }
        )
    return out


def dashboard_snapshot() -> dict[str, Any]:
    status = get_gateway_status()
    settings = config.get_settings()
    connections_result: dict[str, Any] = {"ok": False, "connections": [], "error": "skipped"}
    flows_result: dict[str, Any] = {"ok": False, "flows": [], "error": "skipped"}
    runs_result: dict[str, Any] = {"ok": False, "runs": [], "error": "skipped"}

    if status.get("status") not in ("DISABLED", "UNREACHABLE") and settings.get("api_key") and settings.get("project_id"):
        connections_result = http_client.list_connections(
            settings["base_url"], settings["api_key"], settings["project_id"]
        )
        flows_result = http_client.list_flows(
            settings["base_url"], settings["api_key"], settings["project_id"]
        )
        runs_result = http_client.list_flow_runs(
            settings["base_url"], settings["api_key"], settings["project_id"]
        )
    elif status.get("status") not in ("DISABLED", "UNREACHABLE"):
        connections_result = {
            "ok": False,
            "connections": [],
            "error": "api_key_or_project_id_missing",
            "hint": "Set project_id and an Activepieces Platform API key to list live connections. OAuth for each app still happens inside Activepieces.",
        }

    pieces = _merge_catalog_with_connections(connections_result.get("connections") or [])
    return {
        "gateway": status,
        "pieces": pieces,
        "connections": connections_result,
        "flows": flows_result,
        "activity": {
            "flow_runs": runs_result,
            "ayat_audit": audit.recent(30),
            "pending_approvals": approvals.list_pending(20),
        },
        "permissions": {
            "least_privilege": True,
            "oauth_in_activepieces": True,
            "ayat_stores_app_oauth_tokens": False,
            "sensitive_actions_require_approval": True,
        },
    }


def invoke_integration(
    piece_id: str,
    action: str,
    payload: dict[str, Any] | None = None,
    *,
    webhook_url: str = "",
    approved: bool = False,
    approval_id: str = "",
) -> dict[str, Any]:
    """Invoke via an Activepieces flow webhook after fail-closed approval for sensitive actions.

    Direct MCP tools/call is not faked: without a user OAuth MCP session we only
    support webhook-backed flows the user configured in Activepieces.
    """
    settings = config.get_settings()
    if not settings.get("enabled"):
        return {"ok": False, "error": "gateway_disabled"}
    piece = piece_by_id(piece_id)
    if not piece:
        return {"ok": False, "error": "unknown_piece", "piece_id": piece_id}
    allowed = settings.get("allowed_pieces") or []
    if allowed and piece["id"] not in allowed and piece["piece_name"] not in allowed:
        return {"ok": False, "error": "piece_not_authorised"}

    decision = approvals.classify(piece_id, action, payload)
    if decision["requires_approval"] and not approved:
        pending = approvals.request_approval(
            piece_id,
            action,
            payload,
            reason=f"Sensitive {piece['display_name']} action '{action}'",
            webhook_url=webhook_url,
        )
        return {
            "ok": False,
            "status": "WAITING_APPROVAL",
            "error": "approval_required",
            "approval_id": pending.get("approval_id"),
            "decision": decision,
        }

    if approval_id and approved:
        row = approvals.get_approval(approval_id)
        if not row:
            return {"ok": False, "error": "approval_not_found"}
        if row.get("status") == "WAITING_APPROVAL":
            resolved = approvals.resolve(approval_id, approve=True)
            if not resolved.get("ok"):
                return {"ok": False, "error": "approval_invalid", "detail": resolved}
            row = resolved.get("approval") or {}
        elif row.get("status") != "APPROVED":
            return {"ok": False, "error": "approval_not_approved", "status": row.get("status")}
        webhook_url = webhook_url or str(row.get("webhook_url") or "")
        payload = payload if payload is not None else (row.get("payload") or {})

    if not webhook_url:
        audit.audit(
            "integration.invoke_blocked",
            {"piece_id": piece_id, "action": action, "reason": "webhook_url_required"},
        )
        return {
            "ok": False,
            "error": "webhook_url_required",
            "hint": (
                "Create a flow in Activepieces with a Webhook trigger for this integration, "
                "then pass its webhook URL. AYAT does not invent a live MCP tools/call without OAuth."
            ),
        }

    body = {
        "source": "ayat",
        "piece_id": piece["id"],
        "piece_name": piece["piece_name"],
        "action": action,
        "payload": payload or {},
        "approved": True,
        "ts": time.time(),
    }
    result = http_client.post_webhook(webhook_url, body)
    audit.audit(
        "integration.invoke" if result.get("ok") else "integration.invoke_error",
        {
            "piece_id": piece_id,
            "action": action,
            "ok": result.get("ok"),
            "status_code": result.get("status_code"),
            "error": result.get("error", ""),
        },
    )
    return {
        "ok": bool(result.get("ok")),
        "status": "DISPATCHED" if result.get("ok") else "ERROR",
        "piece": piece,
        "action": action,
        "result": result,
    }


def resolve_approval(approval_id: str, *, approve: bool, execute: bool = True) -> dict[str, Any]:
    resolved = approvals.resolve(approval_id, approve=approve)
    if not resolved.get("ok"):
        return resolved
    row = resolved.get("approval") or {}
    if not approve:
        return {"ok": True, "status": "DENIED", "approval": row}
    if not execute:
        return {"ok": True, "status": "APPROVED", "approval": row}
    return invoke_integration(
        str(row.get("piece_id") or ""),
        str(row.get("action") or ""),
        row.get("payload") or {},
        webhook_url=str(row.get("webhook_url") or ""),
        approved=True,
        approval_id=approval_id,
    )


def list_pending_approvals(limit: int = 40) -> list[dict[str, Any]]:
    return approvals.list_pending(limit)


def receive_webhook(
    payload: dict[str, Any] | None,
    *,
    provided_secret: str = "",
    headers: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Inbound webhook from Activepieces flows → AYAT audit / notifications."""
    settings = config.get_settings()
    expected = str(settings.get("webhook_secret") or "")
    if expected:
        if not provided_secret or not hmac.compare_digest(str(provided_secret), expected):
            audit.audit("integration.webhook_rejected", {"reason": "bad_secret"})
            return {"ok": False, "error": "unauthorized"}
    body = payload or {}
    # Strip anything that looks secret before persisting.
    safe = audit.redact(body if isinstance(body, dict) else {"payload": str(body)[:400]})
    audit.audit("integration.webhook_received", {"keys": list(safe.keys()), "preview": safe})
    try:
        from core.ayat_store import push_notification

        title = str(body.get("title") or body.get("event") or "Activepieces event")
        push_notification(title[:80], str(safe)[:400], severity="INFO", source="Activepieces")
    except Exception:
        pass
    return {"ok": True, "received": True, "headers_seen": sorted((headers or {}).keys())[:20]}

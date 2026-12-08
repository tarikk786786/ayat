"""Thin urllib client for Activepieces REST + health. No fake success on errors."""
from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request
from typing import Any


def _request(
    method: str,
    url: str,
    *,
    headers: dict[str, str] | None = None,
    body: dict[str, Any] | None = None,
    timeout: float = 8.0,
) -> dict[str, Any]:
    data = None
    hdrs = {"User-Agent": "AYAT-Integrations-Gateway/1.0", "Accept": "application/json"}
    if headers:
        hdrs.update(headers)
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        hdrs["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=hdrs, method=method.upper())
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            payload: Any
            try:
                payload = json.loads(raw) if raw.strip() else {}
            except json.JSONDecodeError:
                payload = {"raw": raw[:500]}
            return {
                "ok": 200 <= getattr(resp, "status", 200) < 300,
                "status_code": getattr(resp, "status", 200),
                "data": payload,
            }
    except urllib.error.HTTPError as e:
        err_body = e.read().decode("utf-8", errors="replace")[:400] if e.fp else ""
        return {
            "ok": False,
            "status_code": int(e.code),
            "error": f"HTTP {e.code}",
            "data": err_body,
        }
    except Exception as e:
        return {"ok": False, "status_code": 0, "error": str(e)[:300], "data": None}


def health_check(base_url: str, timeout: float = 4.0) -> dict[str, Any]:
    url = f"{base_url.rstrip('/')}/api/v1/health"
    result = _request("GET", url, timeout=timeout)
    reachable = bool(result.get("ok"))
    return {
        "ok": reachable,
        "reachable": reachable,
        "url": url,
        "status_code": result.get("status_code", 0),
        "error": result.get("error", ""),
        "payload": result.get("data"),
    }


def oauth_discovery(base_url: str, timeout: float = 4.0) -> dict[str, Any]:
    """Probe Activepieces OAuth metadata used by the MCP server (not a full MCP session)."""
    url = f"{base_url.rstrip('/')}/.well-known/oauth-authorization-server"
    result = _request("GET", url, timeout=timeout)
    return {
        "ok": bool(result.get("ok")),
        "url": url,
        "status_code": result.get("status_code", 0),
        "error": result.get("error", ""),
        "payload": result.get("data") if result.get("ok") else None,
    }


def list_connections(
    base_url: str,
    api_key: str,
    project_id: str,
    *,
    limit: int = 50,
    timeout: float = 8.0,
) -> dict[str, Any]:
    if not api_key:
        return {"ok": False, "error": "api_key_missing", "connections": []}
    if not project_id:
        return {"ok": False, "error": "project_id_missing", "connections": []}
    qs = urllib.parse.urlencode({"projectId": project_id, "limit": str(limit)})
    url = f"{base_url.rstrip('/')}/api/v1/app-connections?{qs}"
    result = _request(
        "GET",
        url,
        headers={"Authorization": f"Bearer {api_key}"},
        timeout=timeout,
    )
    if not result.get("ok"):
        return {
            "ok": False,
            "error": result.get("error") or f"HTTP {result.get('status_code')}",
            "connections": [],
            "status_code": result.get("status_code", 0),
        }
    data = result.get("data") or {}
    rows = data.get("data") if isinstance(data, dict) else []
    cleaned = []
    for row in rows or []:
        if not isinstance(row, dict):
            continue
        cleaned.append(
            {
                "id": row.get("id"),
                "display_name": row.get("displayName"),
                "piece_name": row.get("pieceName"),
                "status": row.get("status"),
                "type": row.get("type"),
                "scope": row.get("scope"),
                # Never forward credential material even if an API ever included it.
            }
        )
    return {"ok": True, "connections": cleaned, "next": (data or {}).get("next")}


def list_flows(
    base_url: str,
    api_key: str,
    project_id: str,
    *,
    limit: int = 30,
    timeout: float = 8.0,
) -> dict[str, Any]:
    if not api_key or not project_id:
        return {"ok": False, "error": "api_key_or_project_missing", "flows": []}
    qs = urllib.parse.urlencode({"projectId": project_id, "limit": str(limit)})
    url = f"{base_url.rstrip('/')}/api/v1/flows?{qs}"
    result = _request(
        "GET",
        url,
        headers={"Authorization": f"Bearer {api_key}"},
        timeout=timeout,
    )
    if not result.get("ok"):
        return {
            "ok": False,
            "error": result.get("error") or f"HTTP {result.get('status_code')}",
            "flows": [],
        }
    data = result.get("data") or {}
    rows = data.get("data") if isinstance(data, dict) else []
    flows = []
    for row in rows or []:
        if not isinstance(row, dict):
            continue
        version = row.get("version") if isinstance(row.get("version"), dict) else {}
        flows.append(
            {
                "id": row.get("id"),
                "status": row.get("status"),
                "display_name": version.get("displayName") or row.get("id"),
                "folder_id": row.get("folderId"),
            }
        )
    return {"ok": True, "flows": flows}


def list_flow_runs(
    base_url: str,
    api_key: str,
    project_id: str,
    *,
    limit: int = 20,
    timeout: float = 8.0,
) -> dict[str, Any]:
    if not api_key or not project_id:
        return {"ok": False, "error": "api_key_or_project_missing", "runs": []}
    qs = urllib.parse.urlencode({"projectId": project_id, "limit": str(limit)})
    url = f"{base_url.rstrip('/')}/api/v1/flow-runs?{qs}"
    result = _request(
        "GET",
        url,
        headers={"Authorization": f"Bearer {api_key}"},
        timeout=timeout,
    )
    if not result.get("ok"):
        return {
            "ok": False,
            "error": result.get("error") or f"HTTP {result.get('status_code')}",
            "runs": [],
        }
    data = result.get("data") or {}
    rows = data.get("data") if isinstance(data, dict) else []
    runs = []
    for row in rows or []:
        if not isinstance(row, dict):
            continue
        runs.append(
            {
                "id": row.get("id"),
                "flow_id": row.get("flowId"),
                "status": row.get("status"),
                "start_time": row.get("startTime") or row.get("created"),
                "finish_time": row.get("finishTime"),
            }
        )
    return {"ok": True, "runs": runs}


def post_webhook(webhook_url: str, payload: dict[str, Any], timeout: float = 15.0) -> dict[str, Any]:
    """Fire an Activepieces catch-webhook / flow webhook URL after AYAT approval."""
    if not webhook_url or not str(webhook_url).startswith(("http://", "https://")):
        return {"ok": False, "error": "invalid_webhook_url"}
    result = _request("POST", str(webhook_url), body=payload, timeout=timeout)
    if not result.get("ok"):
        return {
            "ok": False,
            "error": result.get("error") or f"HTTP {result.get('status_code')}",
            "status_code": result.get("status_code", 0),
            "data": result.get("data"),
        }
    return {"ok": True, "status_code": result.get("status_code", 200), "data": result.get("data")}

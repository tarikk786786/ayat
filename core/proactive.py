"""core/proactive.py — Configurable proactive assistance respecting quiet hours & user control.

Never generates fake alerts; inspects actual failed tasks, paused workflows, project
index state, and high-score research candidates before emitting notifications.
"""
from __future__ import annotations

import datetime
import time
from pathlib import Path
from typing import Any

from core.migrations import DB_PATH

_CFG_KEY = "proactive"
_DEFAULT_SETTINGS: dict[str, Any] = {
    "enabled": True,
    "paused": False,
    "quiet_hours": "23:00-07:00",
    "allowed_categories": ["tasks", "failures", "research", "maintenance"],
}


def get_proactive_settings() -> dict[str, Any]:
    try:
        from memory.config_manager import load_api_keys
        raw = (load_api_keys() or {}).get(_CFG_KEY) or {}
        if isinstance(raw, dict):
            return {**_DEFAULT_SETTINGS, **raw}
    except Exception:
        pass
    return dict(_DEFAULT_SETTINGS)


def save_proactive_settings(
    *,
    enabled: bool | None = None,
    paused: bool | None = None,
    quiet_hours: str | None = None,
    allowed_categories: list[str] | None = None,
) -> dict[str, Any]:
    from memory.config_manager import load_api_keys, save_api_keys

    cfg = load_api_keys() or {}
    cur = {**_DEFAULT_SETTINGS, **(cfg.get(_CFG_KEY) or {})}
    if enabled is not None:
        cur["enabled"] = bool(enabled)
    if paused is not None:
        cur["paused"] = bool(paused)
    if quiet_hours is not None:
        cur["quiet_hours"] = str(quiet_hours).strip()
    if allowed_categories is not None:
        cur["allowed_categories"] = [str(x).strip().lower() for x in allowed_categories if str(x).strip()]
    cfg[_CFG_KEY] = cur
    save_api_keys(cfg)
    return cur


def _in_quiet_hours(quiet_spec: str, now_hhmm: str | None = None) -> bool:
    spec = (quiet_spec or "").strip()
    if not spec or "-" not in spec:
        return False
    try:
        s_str, e_str = [p.strip() for p in spec.split("-", 1)]
        sh, sm = [int(x) for x in s_str.split(":", 1)]
        eh, em = [int(x) for x in e_str.split(":", 1)]
        start_m = sh * 60 + sm
        end_m = eh * 60 + em
        if now_hhmm:
            nh, nm = [int(x) for x in now_hhmm.split(":", 1)]
            cur_m = nh * 60 + nm
        else:
            dt = datetime.datetime.now()
            cur_m = dt.hour * 60 + dt.minute
        if start_m <= end_m:
            return start_m <= cur_m < end_m
        # Wraps midnight (e.g. 23:00-07:00)
        return cur_m >= start_m or cur_m < end_m
    except Exception:
        return False


def evaluate_proactive_signals(
    *,
    now_hhmm: str | None = None,
    settings_override: dict[str, Any] | None = None,
    db_path: Path = DB_PATH,
) -> dict[str, Any]:
    """Inspect real runtime signals and push allowed notifications when not paused/quiet."""
    settings = {**get_proactive_settings(), **(settings_override or {})}
    if not settings.get("enabled") or settings.get("paused"):
        return {"ok": True, "status": "PAUSED_OR_DISABLED", "delivered": [], "suppressed": []}

    if _in_quiet_hours(str(settings.get("quiet_hours") or ""), now_hhmm=now_hhmm):
        try:
            from core import event_bus
            event_bus.publish(
                "proactive.suppressed_quiet_hours",
                "proactive",
                {"quiet_hours": settings.get("quiet_hours")},
                action="evaluate_proactive_signals",
                status="SUPPRESSED_QUIET_HOURS",
                summary=f"Proactive notifications deferred during quiet hours ({settings.get('quiet_hours')})",
            )
        except Exception:
            pass
        return {"ok": True, "status": "SUPPRESSED_QUIET_HOURS", "delivered": [], "suppressed": ["quiet_hours"]}

    allowed = set(str(c).lower() for c in (settings.get("allowed_categories") or []))
    candidates: list[dict[str, str]] = []

    # 1. Paused or failed workflows
    try:
        from core.autonomous_runtime import list_workflows
        for wf in list_workflows(limit=10, db_path=db_path):
            if wf["status"] == "PAUSED" and "tasks" in allowed:
                candidates.append({
                    "category": "tasks",
                    "severity": "info",
                    "title": "Paused Autonomous Workflow",
                    "body": f"{wf['objective'][:90]} (step {wf['current_step']})",
                })
            elif wf["status"] == "FAILED" and "failures" in allowed:
                candidates.append({
                    "category": "failures",
                    "severity": "warn",
                    "title": "Failed Autonomous Workflow",
                    "body": f"{wf['objective'][:90]}: {wf.get('error') or 'failed'}",
                })
    except Exception:
        pass

    # 2. Failed recent ORIN tasks
    try:
        from core.orin_control_plane import list_recent_tasks
        for t in list_recent_tasks(limit=8, db_path=db_path):
            if str(t.get("status") or "").upper() == "FAILED" and "failures" in allowed:
                candidates.append({
                    "category": "failures",
                    "severity": "warn",
                    "title": f"Task Failed: {t.get('title', 'Task')[:60]}",
                    "body": str(t.get("result") or "Execution failed")[:140],
                })
    except Exception:
        pass

    # 3. High-score recent research candidates
    if "research" in allowed:
        try:
            from core.evolve.store import list_candidates
            for row in list_candidates(limit=5, db_path=db_path):
                if float(row.get("score_total") or 0) >= 75.0 and row.get("status") == "discovered":
                    candidates.append({
                        "category": "research",
                        "severity": "info",
                        "title": f"Research Discovery: {row.get('name', 'candidate')[:60]}",
                        "body": f"Score {row.get('score_total')} · {row.get('source', '')} ({row.get('license', '')})",
                    })
                    break
        except Exception:
            pass

    delivered: list[dict[str, Any]] = []
    if candidates:
        from core.ayat_store import push_notification
        for item in candidates[:3]:
            nres = push_notification(
                title=item["title"],
                body=item["body"],
                severity=item["severity"].upper(),
                source=f"proactive.{item['category']}",
                db_path=db_path,
            )
            delivered.append({**item, "notification_id": nres.get("id")})

    return {
        "ok": True,
        "status": "DELIVERED" if delivered else "NO_PENDING_SIGNALS",
        "delivered": delivered,
        "suppressed": [],
        "evaluated_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
    }

"""core/production_ops.py — 24/7 lifecycle, performance profiles, log rotation & privacy-safe diagnostics.

Powers:
- Performance profiles: low_resource | balanced | high_performance
- Bounded-backoff ServiceWatchdog + single-instance PID lock
- Log rotation under data_dir()/logs
- Privacy-safe operational support & diagnostic bundle (strips secrets & PII)
"""
from __future__ import annotations

import hashlib
import os
import sqlite3
import time
from pathlib import Path
from typing import Any

from core.migrations import DB_PATH
from core.paths import APP_ID, data_dir

PERFORMANCE_PROFILES: dict[str, dict[str, Any]] = {
    "low_resource": {
        "name": "Low Resource",
        "max_concurrent_workflows": 1,
        "local_only_preferred": True,
        "particle_budget": 180,
        "dpr_max": 1.0,
        "reduced_motion_default": True,
        "cache_limit_mb": 128,
        "watchdog_interval_sec": 30.0,
    },
    "balanced": {
        "name": "Balanced",
        "max_concurrent_workflows": 3,
        "local_only_preferred": False,
        "particle_budget": 420,
        "dpr_max": 1.5,
        "reduced_motion_default": False,
        "cache_limit_mb": 384,
        "watchdog_interval_sec": 15.0,
    },
    "high_performance": {
        "name": "High Performance",
        "max_concurrent_workflows": 6,
        "local_only_preferred": False,
        "particle_budget": 900,
        "dpr_max": 2.0,
        "reduced_motion_default": False,
        "cache_limit_mb": 1024,
        "watchdog_interval_sec": 10.0,
    },
}

_CFG_PROFILE_KEY = "performance_profile"


def get_performance_profile() -> dict[str, Any]:
    """Return active performance profile slug and resource parameters."""
    slug = "balanced"
    try:
        from memory.config_manager import load_api_keys
        raw = str((load_api_keys() or {}).get(_CFG_PROFILE_KEY) or "").strip().lower()
        if raw in PERFORMANCE_PROFILES:
            slug = raw
    except Exception:
        pass
    return {"profile": slug, **PERFORMANCE_PROFILES[slug], "available": list(PERFORMANCE_PROFILES.keys())}


def set_performance_profile(profile: str) -> dict[str, Any]:
    clean = (profile or "").strip().lower()
    if clean not in PERFORMANCE_PROFILES:
        return {"ok": False, "error": f"Unknown profile: {profile}", "available": list(PERFORMANCE_PROFILES.keys())}
    from memory.config_manager import load_api_keys, save_api_keys

    cfg = load_api_keys() or {}
    cfg[_CFG_PROFILE_KEY] = clean
    save_api_keys(cfg)
    return {"ok": True, **get_performance_profile()}


def rotate_logs(*, log_dir: Path | None = None, max_bytes: int = 2_000_000, keep: int = 3) -> dict[str, Any]:
    """Rotate oversized .log files safely without deleting active non-oversized logs."""
    ldir = Path(log_dir) if log_dir is not None else (data_dir() / "logs")
    if not ldir.exists():
        return {"ok": True, "rotated": [], "log_dir": str(ldir)}
    rotated: list[str] = []
    for p in sorted(ldir.glob("*.log")):
        try:
            if p.stat().st_size < max_bytes:
                continue
            for idx in range(keep, 0, -1):
                older = p.with_name(f"{p.name}.{idx}")
                if idx == keep and older.exists():
                    older.unlink(missing_ok=True)
                elif idx < keep and older.exists():
                    older.replace(p.with_name(f"{p.name}.{idx + 1}"))
            first = p.with_name(f"{p.name}.1")
            p.replace(first)
            p.write_text("", encoding="utf-8")
            rotated.append(p.name)
        except OSError:
            continue
    return {"ok": True, "rotated": rotated, "log_dir": str(ldir)}


class SingleInstanceGuard:
    """PID lockfile guard preventing duplicate AYAT runtime instances."""

    def __init__(self, lock_path: Path | None = None):
        self.lock_path = Path(lock_path) if lock_path is not None else (data_dir() / "run" / "ayat_runtime.pid")
        self._acquired = False

    def acquire(self) -> dict[str, Any]:
        self.lock_path.parent.mkdir(parents=True, exist_ok=True)
        if self.lock_path.exists():
            try:
                old_pid = int(self.lock_path.read_text(encoding="utf-8").strip())
                if old_pid != os.getpid():
                    import psutil
                    if psutil.pid_exists(old_pid):
                        return {"ok": False, "status": "ALREADY_RUNNING", "pid": old_pid}
            except Exception:
                pass
        self.lock_path.write_text(str(os.getpid()), encoding="utf-8")
        self._acquired = True
        return {"ok": True, "status": "ACQUIRED", "pid": os.getpid()}

    def release(self) -> None:
        if self._acquired:
            try:
                if self.lock_path.exists() and self.lock_path.read_text(encoding="utf-8").strip() == str(os.getpid()):
                    self.lock_path.unlink(missing_ok=True)
            except Exception:
                pass
            self._acquired = False


class ServiceWatchdog:
    """Bounded-backoff 24/7 health check coordinator (never uncontrolled restart loops)."""

    def __init__(self, *, max_restarts_per_hour: int = 3):
        self.max_restarts_per_hour = max_restarts_per_hour
        self._restart_timestamps: list[float] = []

    def can_restart(self, now: float | None = None) -> bool:
        t = now if now is not None else time.time()
        self._restart_timestamps = [ts for ts in self._restart_timestamps if t - ts <= 3600.0]
        return len(self._restart_timestamps) < self.max_restarts_per_hour

    def record_restart(self, now: float | None = None) -> dict[str, Any]:
        t = now if now is not None else time.time()
        if not self.can_restart(t):
            return {"allowed": False, "status": "RESTART_BUDGET_EXCEEDED", "count_last_hour": len(self._restart_timestamps)}
        self._restart_timestamps.append(t)
        backoff_sec = min(60, 2 ** len(self._restart_timestamps))
        return {"allowed": True, "status": "RESTART_RECORDED", "backoff_sec": backoff_sec, "count_last_hour": len(self._restart_timestamps)}

    def tick(self, *, db_path: Path = DB_PATH) -> dict[str, Any]:
        db_ok = False
        db_msg = ""
        conn = None
        try:
            conn = sqlite3.connect(str(db_path))
            row = conn.execute("PRAGMA integrity_check").fetchone()
            db_ok = bool(row and str(row[0]).lower() == "ok")
            db_msg = str(row[0] if row else "unknown")
        except Exception as exc:
            db_msg = str(exc)
        finally:
            if conn is not None:
                try:
                    conn.close()
                except Exception:
                    pass

        from core.self_engineering import runtime_performance_snapshot
        perf = runtime_performance_snapshot()
        return {
            "ok": db_ok,
            "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
            "database": {"ok": db_ok, "integrity": db_msg},
            "performance": perf,
            "restart_budget_remaining": max(0, self.max_restarts_per_hour - len(self._restart_timestamps)),
            "note": "Desktop GUI actions require desktop runtime; headless API/tasks/proactive loops can run standalone.",
        }


def build_diagnostic_bundle(*, db_path: Path = DB_PATH) -> dict[str, Any]:
    """Privacy-safe operational health & diagnostics snapshot (never exposes secrets or private chats)."""
    from core.brain_orchestrator import get_brain_status
    from core.desktop_services import redact_secrets
    from core.hardware_hal import probe_hardware_hal
    from core.self_engineering import run_self_diagnostics
    from core.voice_pipeline import voice_diagnostics

    watchdog = ServiceWatchdog()
    tick = watchdog.tick(db_path=db_path)
    diag = run_self_diagnostics()
    brain = get_brain_status()
    voice = voice_diagnostics()
    hal = probe_hardware_hal()
    prof = get_performance_profile()

    bundle = {
        "ok": bool(tick["ok"] and diag["ok"]),
        "app": APP_ID,
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "privacy": "Redacted diagnostic bundle — no API keys, tokens, .env values, or private conversation messages.",
        "performance_profile": prof["profile"],
        "health": {
            "database": tick["database"],
            "repository": diag["repository"],
            "security": diag["security"],
            "resources": diag["performance"],
            "brain": {
                "active_provider": brain.get("active_provider"),
                "has_key": bool(brain.get("has_key")),
                "local_only": bool(brain.get("local_only")),
            },
            "voice": {
                "supported_spoken_languages": voice.get("supported_spoken_languages"),
                "speak_ladder": voice.get("speak_ladder"),
            },
            "hardware_hal_summary": hal.get("summary"),
        },
        "runtime_scope": {
            "standalone_services": ["FastAPI dashboard", "Brain/Provider router", "Memory/SQLite", "Autonomous workflows", "Integrations/MCP", "Proactive checks"],
            "desktop_required_features": ["PyQt6 HUD", "Native window_control", "Desktop mouse/keyboard computer_control", "Qt WebView2 host"],
        },
    }
    raw_json = redact_secrets(str(bundle))
    digest = hashlib.sha256(raw_json.encode("utf-8", errors="replace")).hexdigest()[:16]
    bundle["bundle_sha256"] = digest
    return bundle

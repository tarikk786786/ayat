"""core/plugin_catalog.py — Honest plugin inventory for dashboard + desktop EXE.

Scans `plugins/*.py` the same way the Live session does, without requiring a
running JarvisLive instance. Used by `/api/plugins` and gui Plugins page.
Created by Tarik Islam.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from core.paths import app_dir, resource


def plugins_dir() -> Path:
    # Prefer shipped resources (frozen-safe); fall back to app/source tree.
    try:
        candidate = resource("plugins")
        if candidate.is_dir():
            return candidate
    except Exception:
        pass
    return app_dir() / "plugins"


def list_plugin_catalog() -> dict[str, Any]:
    """Return catalogue rows: valid/invalid/enabled, never invents CONNECTED."""
    from core.plugin_loader import discover_plugins
    from memory.config_manager import get_plugin_enabled

    pdir = plugins_dir()
    # Empty core set so catalogue listing does not mark user plugins as builtin.
    registry = discover_plugins(pdir, core_tool_names=set(), logger=lambda _m: None)
    rows = registry.list_for_ui()
    for row in rows:
        if row.get("valid"):
            row["enabled"] = bool(get_plugin_enabled(row["name"], default=True))
        else:
            row["enabled"] = False
    enabled_count = sum(1 for r in rows if r.get("valid") and r.get("enabled"))
    return {
        "ok": True,
        "plugins_dir": str(pdir),
        "count": len(rows),
        "valid_count": sum(1 for r in rows if r.get("valid")),
        "enabled_count": enabled_count,
        "plugins": rows,
        "note": (
            "Plugins load automatically when a valid plugins/<name>.py exists. "
            "Toggle persists in api_keys.json; disabled plugins stay on disk."
        ),
    }


def set_plugin_enabled(name: str, enabled: bool) -> dict[str, Any]:
    from memory.config_manager import get_plugin_enabled, save_plugin_enabled

    clean = (name or "").strip()
    if not clean:
        return {"ok": False, "error": "plugin name required"}
    save_plugin_enabled(clean, bool(enabled))
    return {
        "ok": True,
        "name": clean,
        "enabled": bool(get_plugin_enabled(clean, default=bool(enabled))),
    }

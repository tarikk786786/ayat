"""tools/test_plugin_catalog.py — Plugins catalogue honesty + companion plugins present."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def test_catalog_lists_companion_plugins():
    from core.plugin_catalog import list_plugin_catalog

    data = list_plugin_catalog()
    assert data["ok"] is True
    names = {p["name"] for p in data["plugins"] if p.get("valid")}
    assert "companion_checkin" in names, names
    assert "jarvis_status" in names, names
    # Underscore helpers must not appear as runnable plugins
    assert "my_plugin" not in names
    print(f"PASS  plugins valid={data['valid_count']} enabled={data['enabled_count']}")


def test_jarvis_status_runs():
    from plugins import jarvis_status

    out = jarvis_status.run({"detail": "full"})
    assert isinstance(out, str) and "AYAT" in out
    # Must not claim a fake live MCP/WebView connection string.
    assert "MCP CONNECTED" not in out.upper()
    print(f"PASS  jarvis_status → {out[:120]}…")


def test_companion_checkin_runs():
    from plugins import companion_checkin

    out = companion_checkin.run({"mood_hint": "tired"})
    assert "Assalamu Alaikum" in out or "Tarik" in out
    print(f"PASS  companion_checkin → {out[:120]}…")


if __name__ == "__main__":
    test_catalog_lists_companion_plugins()
    test_jarvis_status_runs()
    test_companion_checkin_runs()
    print("\nALL PLUGIN CATALOG CHECKS PASSED")

"""core/desktop_browser.py — Built-in browser backend probe for AYAT desktop.

UI browser (user-visible) must be lightweight WebView2 on Windows.
Playwright is automation-only and must not be used as the visible browser.

This module is import-safe without Qt. Widget embedding happens in gui/.
"""
from __future__ import annotations

import sys
from typing import Any


def webview2_status() -> dict[str, Any]:
    """Honest probe: is a WebView2-capable embed available?"""
    if sys.platform != "win32":
        return {
            "ok": False,
            "status": "UNSUPPORTED_OS",
            "engine": None,
            "note": "Built-in WebView2 browser targets Windows. Use external browser or Playwright automation on this OS.",
        }
    # Prefer Qt-native embed.
    try:
        import qtwebview2  # noqa: F401

        return {
            "ok": True,
            "status": "AVAILABLE",
            "engine": "qtwebview2",
            "note": "qtwebview2 importable — embed via gui Browser page on Windows with WebView2 runtime.",
        }
    except Exception:
        pass
    try:
        import webview  # noqa: F401

        return {
            "ok": True,
            "status": "AVAILABLE_FALLBACK",
            "engine": "pywebview",
            "note": "pywebview available as fallback window (EdgeChromium). Prefer qtwebview2 for in-Qt tabs.",
        }
    except Exception:
        pass
    return {
        "ok": False,
        "status": "INSTALL_REQUIRED",
        "engine": None,
        "note": "Install WebView2 Evergreen Runtime and pip package qtwebview2 (or pywebview). HUD still works without the browser panel.",
    }


def playwright_automation_status() -> dict[str, Any]:
    """Separate from UI browser — automation driver only."""
    try:
        import playwright  # noqa: F401
    except Exception as exc:
        return {
            "ok": False,
            "status": "NOT_INSTALLED",
            "note": f"Playwright package missing: {exc}",
        }
    return {
        "ok": True,
        "status": "DRIVER_PRESENT",
        "note": "Playwright driver present. Prefer channel=chrome/msedge; do not require bundled Chromium in base EXE.",
    }

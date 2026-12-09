"""core/desktop_browser.py — Lightweight Windows WebView2 Desktop Browser Adapter.

Selects backend honestly (ADR-EXE-2):
  1. `qtwebview2` native QWidget WebView2 integration (preferred in PyQt6 MainWindow)
  2. `pywebview` EdgeChromium owned window fallback
  3. Honest `INSTALL_REQUIRED` / `UNAVAILABLE` status (never fakes a working embedded browser)
"""
from __future__ import annotations

import importlib.util
import platform
from typing import Any


_EDGE_WEBVIEW2_CLIENT_GUID = "{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}"


def probe_webview2_runtime() -> dict[str, Any]:
    """Detect whether Microsoft Edge WebView2 Runtime is installed on this host."""
    sys_name = platform.system()
    if sys_name != "Windows":
        return {"installed": False, "status": "UNSUPPORTED_OS", "version": "", "os": sys_name}

    try:
        import winreg  # type: ignore

        roots = (
            (winreg.HKEY_LOCAL_MACHINE, rf"SOFTWARE\WOW6432Node\Microsoft\EdgeUpdate\Clients\{_EDGE_WEBVIEW2_CLIENT_GUID}"),
            (winreg.HKEY_LOCAL_MACHINE, rf"SOFTWARE\Microsoft\EdgeUpdate\Clients\{_EDGE_WEBVIEW2_CLIENT_GUID}"),
            (winreg.HKEY_CURRENT_USER, rf"Software\Microsoft\EdgeUpdate\Clients\{_EDGE_WEBVIEW2_CLIENT_GUID}"),
        )
        for hive, subkey in roots:
            try:
                with winreg.OpenKey(hive, subkey) as k:
                    ver, _ = winreg.QueryValueEx(k, "pv")
                    if str(ver or "").strip():
                        return {
                            "installed": True,
                            "status": "READY",
                            "version": str(ver).strip(),
                            "os": sys_name,
                        }
            except OSError:
                continue
    except Exception as exc:
        return {"installed": False, "status": "PROBE_ERROR", "version": "", "error": str(exc), "os": sys_name}

    return {
        "installed": False,
        "status": "INSTALL_REQUIRED",
        "version": "",
        "guidance": "Install Microsoft Edge WebView2 Evergreen Runtime from https://developer.microsoft.com/en-us/microsoft-edge/webview2/",
        "os": sys_name,
    }


def browser_backend_status() -> dict[str, Any]:
    """Return honest capability report for built-in browser + automation browser."""
    wv2 = probe_webview2_runtime()
    has_qtwebview2 = importlib.util.find_spec("qtwebview2") is not None
    has_pywebview = importlib.util.find_spec("webview") is not None
    has_playwright = importlib.util.find_spec("playwright") is not None

    if wv2.get("installed") and has_qtwebview2:
        backend = "qtwebview2"
        status = "READY"
    elif wv2.get("installed") and has_pywebview:
        backend = "pywebview"
        status = "FALLBACK_WINDOW"
    elif not wv2.get("installed"):
        backend = "none"
        status = str(wv2.get("status") or "INSTALL_REQUIRED")
    else:
        backend = "system_fallback"
        status = "PACKAGE_MISSING"

    return {
        "backend": backend,
        "status": status,
        "webview2_runtime": wv2,
        "packages": {
            "qtwebview2": has_qtwebview2,
            "pywebview": has_pywebview,
            "playwright": has_playwright,
        },
        "playwright_mode": "channel=chrome|msedge (system browser preferred; unbundled Chromium)",
    }


def webview2_status() -> dict[str, Any]:
    """Return WebView2 runtime + host adapter availability summary."""
    report = browser_backend_status()
    wv2 = dict(report.get("webview2_runtime") or {})
    wv2["backend"] = report.get("backend", "none")
    wv2["status"] = report.get("status", wv2.get("status", "UNKNOWN"))
    return wv2


def playwright_automation_status() -> dict[str, Any]:
    """Return Playwright automation readiness without launching a browser."""
    has_pw = importlib.util.find_spec("playwright") is not None
    return {
        "installed": has_pw,
        "status": "READY" if has_pw else "INSTALL_REQUIRED",
        "mode": "system_browser_channel",
    }

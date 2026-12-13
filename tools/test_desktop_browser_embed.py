"""Honesty checks for EXE-3 WebView embed helper."""
from __future__ import annotations
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

def test_try_create_qt_webview_honesty():
    from core.desktop_browser import try_create_qt_webview, webview2_status
    st = webview2_status()
    res = try_create_qt_webview()
    assert res.get("widget") is None or res.get("ok")
    if st.get("status") == "UNSUPPORTED_OS":
        assert res.get("ok") is False
    print("PASS  try_create_qt_webview honesty", res.get("status"))

if __name__ == "__main__":
    test_try_create_qt_webview_honesty()

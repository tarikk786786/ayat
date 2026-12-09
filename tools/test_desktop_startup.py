"""Headless PyQt6 desktop application startup & performance smoke test.

Verifies MainWindow + JarvisUI launch cleanly under QT_QPA_PLATFORM=offscreen,
instantiate all desktop spatial OS stack pages, propagate Web OS URL signals,
and record real process resource metrics without crashing.
"""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def test_pyqt6_offscreen_startup() -> None:
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    with tempfile.TemporaryDirectory() as tmp:
        os.environ["AYAT_DATA_DIR"] = tmp
        from ui import JarvisUI
        from core.self_engineering import runtime_performance_snapshot

        face = str(ROOT / "face.png") if (ROOT / "face.png").is_file() else ""
        hud = JarvisUI(face)
        try:
            win = hud._win
            assert win is not None
            pages = getattr(win, "_pages_map", {})
            for required in (
                "command",
                "office",
                "brain",
                "voice",
                "avatar",
                "skills",
                "plugins",
                "mcp",
                "agents",
                "memory",
                "desktop",
                "browser",
                "webos",
                "security",
                "settings",
            ):
                assert required in pages, f"Missing desktop stack page: {required}"

            hud.set_web_os_url("http://127.0.0.1:8765/")
            hud._app.processEvents()
            assert win._web_os_url == "http://127.0.0.1:8765"

            perf = runtime_performance_snapshot()
            assert perf["ok"] is True
            assert perf.get("process_rss_mb", 0) > 0
            print(
                f"PASS  PyQt6 offscreen startup ({len(pages)} stack pages, "
                f"RSS={perf.get('process_rss_mb')} MB)"
            )
        finally:
            try:
                hud._win.close()
                hud._app.processEvents()
            except Exception:
                pass


if __name__ == "__main__":
    test_pyqt6_offscreen_startup()
    print("\nALL DESKTOP STARTUP TESTS PASSED")

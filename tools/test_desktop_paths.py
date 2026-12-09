"""EXE-1: frozen/writable path rules + desktop browser honesty probes."""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def test_source_data_dir_is_repo_root():
    os.environ.pop("AYAT_DATA_DIR", None)
    from core import paths

    assert paths.is_compiled() is False
    assert paths.data_dir() == paths._SOURCE_ROOT
    assert paths.app_dir() == paths._SOURCE_ROOT


def test_ayat_data_dir_override():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        os.environ["AYAT_DATA_DIR"] = str(root)
        try:
            from core import paths

            assert paths.data_dir() == root.resolve()
            ensured = paths.ensure_data_dirs()
            assert ensured == root.resolve()
            for sub in ("config", "memory", "logs", "models"):
                assert (root / sub).is_dir()
            assert paths.api_keys_file() == root / "config" / "api_keys.json"
        finally:
            os.environ.pop("AYAT_DATA_DIR", None)


def test_frozen_uses_localappdata_not_install_dir():
    from core import paths

    real_is_compiled = paths.is_compiled
    os.environ.pop("AYAT_DATA_DIR", None)
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        prev_keys = {k: os.environ.get(k) for k in ("LOCALAPPDATA", "XDG_DATA_HOME", "APPDATA")}
        try:
            paths.is_compiled = lambda: True  # type: ignore[method-assign]
            if sys.platform == "win32":
                local = root / "Local"
                local.mkdir()
                os.environ["LOCALAPPDATA"] = str(local)
                expected = local / "AYAT"
            else:
                xdg = root / "xdg"
                xdg.mkdir()
                os.environ["XDG_DATA_HOME"] = str(xdg)
                expected = xdg / "ayat"
            d = paths.data_dir()
            assert d == expected
            assert d != paths.app_dir()
        finally:
            paths.is_compiled = real_is_compiled  # type: ignore[method-assign]
            for k, v in prev_keys.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v


def test_desktop_browser_probe_is_honest():
    from core.desktop_browser import playwright_automation_status, webview2_status

    st = webview2_status()
    assert "ok" in st and "status" in st and "note" in st
    if sys.platform != "win32":
        assert st["ok"] is False
        assert st["status"] == "UNSUPPORTED_OS"
    auto = playwright_automation_status()
    assert "ok" in auto and "status" in auto
    assert "Playwright" not in str(st.get("engine") or "")


if __name__ == "__main__":
    test_source_data_dir_is_repo_root()
    print("PASS: source data_dir")
    test_ayat_data_dir_override()
    print("PASS: AYAT_DATA_DIR override")
    test_frozen_uses_localappdata_not_install_dir()
    print("PASS: frozen LocalAppData")
    test_desktop_browser_probe_is_honest()
    print("PASS: desktop browser probe")

"""tools/test_frozen_paths.py — Verify ADR-EXE-5 frozen writable data vs read-only bundle paths."""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def test_frozen_paths_separation() -> None:
    from core import paths

    # 1. Source mode keeps data_dir == repo root
    assert paths.is_compiled() is False
    assert paths.data_dir().resolve() == ROOT.resolve()

    # 2. Frozen simulation uses %LOCALAPPDATA%/AYAT while resource() points at _MEIPASS
    with tempfile.TemporaryDirectory() as tmp_local, tempfile.TemporaryDirectory() as tmp_bundle:
        old_frozen = getattr(sys, "frozen", None)
        old_meipass = getattr(sys, "_MEIPASS", None)
        old_local = os.environ.get("LOCALAPPDATA")
        old_override = os.environ.pop("AYAT_DATA_DIR", None)
        try:
            sys.frozen = True  # type: ignore[attr-defined]
            sys._MEIPASS = tmp_bundle  # type: ignore[attr-defined]
            os.environ["LOCALAPPDATA"] = tmp_local

            dd = paths.data_dir()
            assert Path(tmp_local) / "AYAT" == dd
            res = paths.resource("core", "prompt.txt")
            assert Path(tmp_bundle) / "core" / "prompt.txt" == res
            assert dd != Path(tmp_bundle)

            created = paths.ensure_data_dirs()
            assert (created / "config" / "api_keys.json").is_file()
            assert (created / "memory").is_dir()
            assert (created / "logs").is_dir()
            assert (created / "models").is_dir()
        finally:
            if old_frozen is None:
                delattr(sys, "frozen")
            else:
                sys.frozen = old_frozen  # type: ignore[attr-defined]
            if old_meipass is None:
                delattr(sys, "_MEIPASS")
            else:
                sys._MEIPASS = old_meipass  # type: ignore[attr-defined]
            if old_local is None:
                os.environ.pop("LOCALAPPDATA", None)
            else:
                os.environ["LOCALAPPDATA"] = old_local
            if old_override is not None:
                os.environ["AYAT_DATA_DIR"] = old_override


def test_desktop_browser_probe() -> None:
    from core.desktop_browser import browser_backend_status

    st = browser_backend_status()
    assert "backend" in st and "status" in st
    assert isinstance(st.get("webview2_runtime"), dict)
    assert "installed" in st["webview2_runtime"]


if __name__ == "__main__":
    test_frozen_paths_separation()
    print("PASS  test_frozen_paths_separation")
    test_desktop_browser_probe()
    print("PASS  test_desktop_browser_probe")

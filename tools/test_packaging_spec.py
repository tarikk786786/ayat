"""tools/test_packaging_spec.py — Linux-runnable packaging scaffold checks (no EXE smoke)."""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
    spec = (ROOT / "packaging/ayat.spec").read_text(encoding="utf-8")
    for needle in (
        "../main.py",
        "dashboard/static",
        "plugins",
        "actions",
        "skills",
        "gui",
        "core",
        "hiddenimports",
        "edge_tts",
        "PyQt6",
        "mcp",
    ):
        assert needle in spec, needle
    assert (ROOT / "packaging/build_windows.ps1").is_file()
    assert (ROOT / "packaging/smoke_windows.ps1").is_file()
    smoke = (ROOT / "packaging/smoke_windows.ps1").read_text(encoding="utf-8")
    assert "WebView2" in smoke and "AYAT.exe" in smoke
    wf = (ROOT / ".github/workflows/windows-exe.yml").read_text(encoding="utf-8")
    assert "windows-latest" in wf and "PyInstaller" in wf
    print("PASS  packaging spec datas/hiddenimports + smoke + CI workflow present")


if __name__ == "__main__":
    main()

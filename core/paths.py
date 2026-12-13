"""
core/paths.py — where AYAT keeps read-only bundled assets vs writable user data.

    from core.paths import data_dir, data, resource, ensure_data_dirs, APP_ID

From source:
    `data_dir()` resolves to the project root so local config/ and memory/
    stay untouched.
Inside a frozen Windows/macOS/Linux package (`sys.frozen` / Nuitka):
    `resource(...)` resolves inside the read-only bundle (`sys._MEIPASS` / install dir),
    while `data_dir()` resolves to a writable user directory (`%LOCALAPPDATA%\\AYAT` on
    Windows) so Program Files installs never fail trying to write config/logs/memory.
"""
from __future__ import annotations

import json
import os
import platform
import sys
from pathlib import Path

APP_ID = "AYAT"
LEGACY_APP_IDS: tuple[str, ...] = ("Jarvis",)


def configure_console() -> None:
    """Make stdout/stderr survive non-UTF-8 Windows code pages (cp1252 etc.).

    Emoji status prints are used all over AYAT; on a legacy console code page
    they raise UnicodeEncodeError and can kill a session mid-loop. Mirrors the
    guard already in main.py so every entrypoint (launcher, dashboard,
    tools/tests importing core.paths) gets the same protection. Never fatal.
    """
    for _stream in ("stdout", "stderr"):
        try:
            _s = getattr(sys, _stream, None)
            if _s is not None and hasattr(_s, "reconfigure"):
                _s.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

_SOURCE_ROOT = Path(__file__).resolve().parent.parent


def is_compiled() -> bool:
    """True inside a frozen build (PyInstaller, Nuitka)."""
    return "__compiled__" in globals() or bool(getattr(sys, "frozen", False))


def app_dir() -> Path:
    """The folder the program binary or source checkout itself lives in."""
    return Path(sys.executable).resolve().parent if is_compiled() else _SOURCE_ROOT


def _user_writable_root() -> Path:
    sys_name = platform.system()
    if sys_name == "Windows":
        base = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
        return Path(base) / APP_ID
    if sys_name == "Darwin":
        return Path.home() / "Library" / "Application Support" / APP_ID
    xdg = os.environ.get("XDG_DATA_HOME") or str(Path.home() / ".local" / "share")
    return Path(xdg) / APP_ID.lower()


def data_dir() -> Path:
    """The writable folder where config/, memory/, logs/, and models/ live."""
    override = (os.environ.get("AYAT_DATA_DIR") or "").strip()
    if override:
        return Path(override).expanduser().resolve()
    if is_compiled():
        return _user_writable_root()
    return _SOURCE_ROOT


def ensure_data_dirs() -> Path:
    """Create standard writable subdirectories + safe empty api_keys.json scaffold."""
    root = data_dir()
    for sub in ("config", "memory", "logs", "models"):
        (root / sub).mkdir(parents=True, exist_ok=True)
    keys_file = root / "config" / "api_keys.json"
    if not keys_file.exists():
        scaffold = {
            "assistant_name": "AYAT",
            "user_name": "Tarik",
            "local_only": False,
            "dashboard_https": False,
            "policy_mode": "balanced",
            "providers": {"mode": "gemini", "creds": {}},
        }
        try:
            keys_file.write_text(json.dumps(scaffold, indent=2), encoding="utf-8")
        except Exception:
            pass
    return root


def resource(*parts: str) -> Path:
    """A file that ships with the program, e.g. resource("models", "face", "x.onnx")."""
    base = Path(getattr(sys, "_MEIPASS", "")) if getattr(sys, "_MEIPASS", None) else _SOURCE_ROOT
    return base.joinpath(*parts)


def data(*parts: str) -> Path:
    """A path under data_dir(). The parent folder is NOT created."""
    return data_dir().joinpath(*parts)


def config_dir() -> Path:
    return data("config")


def memory_dir() -> Path:
    return data("memory")


def api_keys_file() -> Path:
    """config/api_keys.json — the settings file every module reads."""
    return data("config", "api_keys.json")


def pip_install_argv(*packages: str) -> list[str] | None:
    """argv that installs packages for this program, or None in a frozen build."""
    if is_compiled():
        return None
    return [sys.executable, "-m", "pip", "install", *packages]


def missing_hint(package: str) -> str:
    """One sentence on how to get a missing package."""
    if is_compiled():
        return f"This version of the app does not include '{package}'."
    return f"Install it with: pip install {package}"


def user_python() -> str | None:
    """A Python for running the user's own code: this one from source, else
    whatever is on PATH (never the Microsoft Store placeholder)."""
    if not is_compiled():
        return sys.executable
    import shutil
    for name in ("python", "python3", "py"):
        found = shutil.which(name)
        if found and "WindowsApps" not in found:
            return found
    return None

"""
core/paths.py — where AYAT keeps its files, under the names plugins use.

    from core.paths import data_dir, data, resource, APP_ID

From source: project root is both app and data.
Frozen / installed EXE: read-only resources live beside the EXE / in
``sys._MEIPASS``; writable config/memory/logs live under the per-user
data directory (``%LOCALAPPDATA%/AYAT`` on Windows, ``~/.local/share/AYAT``
elsewhere) so installs under Program Files stay writable.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

# Product id for OS keyring / secret binding. Legacy "Jarvis" still decrypts.
APP_ID = "AYAT"
LEGACY_APP_IDS: tuple[str, ...] = ("Jarvis",)

_SOURCE_ROOT = Path(__file__).resolve().parent.parent


def is_compiled() -> bool:
    """True inside a frozen build (PyInstaller, Nuitka)."""
    return "__compiled__" in globals() or bool(getattr(sys, "frozen", False))


def app_dir() -> Path:
    """The folder the program itself is in (install dir when frozen)."""
    return Path(sys.executable).parent if is_compiled() else _SOURCE_ROOT


def _default_user_data_dir() -> Path:
    if sys.platform == "win32":
        root = os.environ.get("LOCALAPPDATA") or os.environ.get("APPDATA")
        if root:
            return Path(root) / APP_ID
        return Path.home() / "AppData" / "Local" / APP_ID
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / APP_ID
    xdg = os.environ.get("XDG_DATA_HOME")
    if xdg:
        return Path(xdg) / APP_ID.lower()
    return Path.home() / ".local" / "share" / APP_ID.lower()


def data_dir() -> Path:
    """Writable folder for config/, memory/, logs/.

    Override with env ``AYAT_DATA_DIR`` (absolute path) for tests/portable mode.
    Frozen builds never write into the install/Program Files tree.
    """
    override = (os.environ.get("AYAT_DATA_DIR") or "").strip()
    if override:
        return Path(override).expanduser().resolve()
    if is_compiled():
        return _default_user_data_dir()
    return _SOURCE_ROOT


def ensure_data_dirs() -> Path:
    """Create the standard writable layout; return data_dir()."""
    root = data_dir()
    for sub in ("config", "memory", "memory/backups", "logs", "models"):
        (root / sub).mkdir(parents=True, exist_ok=True)
    return root


def resource(*parts: str) -> Path:
    """A file that ships with the program, e.g. resource("models", "face", "x.onnx")."""
    base = Path(getattr(sys, "_MEIPASS", "")) if getattr(sys, "_MEIPASS", None) else _SOURCE_ROOT
    if not base:
        base = app_dir() if is_compiled() else _SOURCE_ROOT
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

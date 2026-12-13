# INSTALLATION — AYAT × Mark-LVIII

Reproducible local setup for Windows, Linux/WSL, and optional containerized services.

## Prerequisites
- Python **3.11+** (tested on **3.12.13**)
- Node.js **18+ / 20+** and `npm` (for rebuilding `dashboard/web/` -> `dashboard/static/os/`)
- Git

## Automated Windows Setup
Run from repository root (`Mark-LVIII/`):
```powershell
powershell -ExecutionPolicy Bypass -File scripts\setup_windows.ps1
```
Pass `-Repair` to repair `.venv` / `node_modules` or `-SkipFrontend` when using prebuilt `dashboard/static/os/`.

## Manual Setup (Cross-Platform)
```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
npm --prefix dashboard/web ci
npm --prefix dashboard/web run build
.\.venv\Scripts\python.exe -c "from core.paths import ensure_data_dirs; from core.migrations import run_migrations; ensure_data_dirs(); run_migrations()"
```

## Launch
- Full desktop PyQt6 HUD + API server: `.\.venv\Scripts\python.exe main.py`
- Executable/Web launcher: `.\.venv\Scripts\python.exe ayat_launcher.py`

## Uninstall
- Source install: deactivate `.venv`, delete `.venv/`, and remove user data under `%LOCALAPPDATA%\AYAT` only after backing up `memory/`.
- Packaged Windows EXE (`install_ayat_exe.ps1`): use Windows Settings → Installed Apps → **AYAT Personal AI OS**, which removes `%LOCALAPPDATA%\Programs\AYAT` and shortcuts.

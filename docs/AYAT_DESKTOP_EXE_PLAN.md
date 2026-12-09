# AYAT Windows Desktop EXE Architecture & Build Plan

## Locked Architecture Decision Records
- **ADR-EXE-1 (UI Shell):** Retain the existing PyQt6 `MainWindow` (`gui/`) + FastAPI Web OS shell (`dashboard/server.py`, `dashboard/static/os/`). Do not rewrite the primary app into Electron or Tauri v1.
- **ADR-EXE-2 (Built-in Browser):** Primary Microsoft Edge WebView2 (`qtwebview2` inside PyQt6, `pywebview` EdgeChromium fallback), probed honestly via `core/desktop_browser.py` (`INSTALL_REQUIRED` when WebView2 runtime is absent). No CEF or bundled Chromium for UI viewing.
- **ADR-EXE-3 (Automation Browser):** Use `playwright` targeting `channel="chrome"` / `"msedge"` installed on the host instead of bundling ~170 MB Chromium inside the base EXE.
- **ADR-EXE-4 (Packaging):** PyInstaller one-folder (`dist/AYAT/AYAT.exe` via `AYAT.spec`) installed to `%LOCALAPPDATA%\Programs\AYAT` via `install_ayat_exe.ps1` with Desktop, Start Menu, and Startup shortcuts.
- **ADR-EXE-5 (Data vs Bundle Paths):** `core/paths.py` separates read-only `resource(...)` (`sys._MEIPASS`) from writable `data_dir()` (`%LOCALAPPDATA%\AYAT\` when frozen, or `AYAT_DATA_DIR` override; project root when running from source). `ensure_data_dirs()` creates `config/`, `memory/`, `logs/`, `models/`, and safe `config/api_keys.json` scaffold on first run.
- **ADR-EXE-6 (Local Services):** Local FastAPI + WebSocket + FastMCP 4 gateway binds `127.0.0.1:8765` (with configurable `AYAT_PORT`), derives UI host/WS/TLS dynamically via `/api/bootstrap`, and enforces Bearer auth, `_reject_cross_site`, and `inputlock` (Face Lock) checks.

## Size Budget & Bundled Assets
- Base Python + PyQt6 + FastAPI + FastMCP 4 + React `dashboard/static/os` bundle targets < 250 MB before optional heavy speech/browser weights (`faster-whisper`, Playwright browsers downloaded on demand).
- Never bake `config/api_keys.json`, `.env`, or `config/sessions.json` secrets into `PYZ`/datas.

## Windows Verification Checklist
- [x] `tools/test_frozen_paths.py`: verifies frozen `%LOCALAPPDATA%\AYAT` vs `_MEIPASS` separation and `desktop_browser.py` probe.
- [x] `AYAT.spec`: adds `_ROOT` to `sys.path` and `pathex` so all `core.*`, `actions.*`, `providers.*`, `memory.*`, `gui.*`, `fastmcp`, and `mcp` submodules bundle completely (zero `No module named 'core.undo'` errors).
- [ ] Double-click `AYAT.exe` visually on desktop (`required on user PC` for desktop GPU/HWND rendering; HTTP daemon & API verified automatically).

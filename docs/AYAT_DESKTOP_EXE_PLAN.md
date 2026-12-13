# AYAT Desktop EXE Plan (PyQt6 + WebView2)

Creator: Tarik Islam · Target: Windows `AYAT.exe` · Stack: PyInstaller + Edge WebView2 (not Electron/CEF)

## Dual-surface rule

Every user-facing change ships in:

1. **Core** — `core/` shared logic
2. **Desktop application** — `gui/` pages / `ui.py` player APIs (required)
3. **Web OS** — `dashboard/` when the feature has a browser view

Web-only UI for something the user can see in AYAT is incomplete.

## Packaging goals

| ID | Goal | Status |
|---|---|---|
| EXE-0 | Plan + honesty probes (`core/desktop_browser.py`) | Done |
| EXE-1 | Frozen writable paths → `%LOCALAPPDATA%/AYAT` via `core.paths` | Done (tests gate) |
| EXE-2 | Local dashboard host + **Web OS Host** desktop page | **Done** — `WebOSPage` + `JarvisUI.set_web_os_url` from `main.py`; `/api/desktop/status` web mirror |
| EXE-3 | In-Qt WebView2 embed (`qtwebview2`) on **Built-in Browser** + Web OS Host | Probe + TRY EMBED wired; **Windows runtime pending** |
| EXE-4 | PyInstaller one-folder / one-file recipe + WebView2 runtime note | **Done (CI)** — `windows-exe.yml` on `windows-latest` produced `AYAT-windows-onedir` + `AYAT-windows-smoke-script` (first green `48255476279`; expanded datas/hiddenimports also green `48255990774`). Spec + `build_windows.ps1` retained for local builds. |
| EXE-5 | Windows smoke on user machine (GUI + browser + data write) | **Soft-smoke CI green** — run `48258048011`, `stayed_up`+`webview2` true (see `docs/AYAT_EXE_SMOKE_EVIDENCE.md`). Full interactive desktop QA still recommended manually. |

## Architecture choices (research-backed)

- **UI shell:** existing PyQt6 HUD (`gui/`), not a second Electron app.
- **Built-in browser:** WebView2 (Edge Chromium system runtime). Prefer `qtwebview2` for tabs inside Qt; `pywebview` only as fallback window.
- **Automation:** Playwright remains **automation-only** (`channel=msedge` / Chrome). Never the visible browser pane.
- **Data:** Frozen builds must not write under Program Files. Use `AYAT_DATA_DIR` override or `%LOCALAPPDATA%/AYAT` (`core.paths.data_dir()`).

## Desktop pages added

- **BROWSER** — URL chrome + honest engine / Playwright status; opens system browser until WebView2 host lands.
- **WEB OS** — reports local dashboard URL / `/api/health`; opens system browser when host URL is set.

## Web mirror

- `GET /api/desktop/status` — frozen flag, data/app dirs, WebView2 + Playwright honesty (auth required).
- Settings section **Desktop Host** panel in `dashboard/web` consumes that API.

## Non-goals (this slice)

- Full PyInstaller spec check-in before Windows verification
- Bundled Chromium for Playwright
- CEF / Electron

# Computer Use & Automation (Part G)

## Architecture

Mark-LVIII × AYAT unifies desktop automation, browser control, window management, screen inspection, terminal execution, and scheduled routines under `core.permission_broker` and `core.event_bus`:

- `actions/computer_control.py`: GUI typing, clicking, hotkeys, screenshots (`_safe_screenshot_path` restricted under user home), element lookup (`screen_find`, `screen_click`), and safe `close_app` (never closes the assistant's own process tree). Enforces `permission_broker.check_access("computer_control")` and emits `computer_use.*` audit events to `core.event_bus`.
- `actions/window_control.py`: Native Windows (`user32`/`dwmapi`), macOS (`osascript`), and Linux (`wmctrl`/`xdotool`) window listing, focus, minimize/maximize/restore, monitor snapping, per-app volume, and `close_others` confirmation gate (`core.confirm`).
- `actions/browser_control.py`: Dual-mode browser automation — native default browser URL navigation (`go_to`, `search`, `new_tab`) paired with lazy-loaded Playwright (`smart_click`, `smart_type`, `fill_form`, DOM inspection, screenshot) with unified `computer_use.browser` event auditing.
- `core/desktop_browser.py`: Honest Windows WebView2 runtime + Playwright readiness probe (`browser_backend_status()`, `webview2_status()`, `playwright_automation_status()`). Never fakes an embedded WebView.
- `core/desktop_services.py`: Authorised local terminal (`execute_terminal`) with destructive regex gate (`_DESTRUCTIVE_RE` -> `APPROVAL_REQUIRED` unless explicitly `approved=True`), secret redaction, `permission_broker` check, dual `ayat_logs.db` + `core.event_bus` logging, live RSS news feeds, and multi-device pairing/revocation.
- `actions/routines.py` + `core/routines/`: Scheduled (`time`), `startup`, and `idle` routines with quiet hours, delivery targeting, and `say` / `prompt` / `task` execution modes.

## Safety & Verification

- Destructive terminal commands (`Remove-Item`, `Format-Volume`, `Stop-Computer`, `rm -rf`, `reg delete`, etc.) return `APPROVAL_REQUIRED` (HTTP/exit 403) unless `approved=True`.
- Explicit `denied` state in `core.permission_broker` blocks mutating `computer_control`, `window_control`, and `execute_terminal` calls fail-closed while allowing read-only status/listing/screenshot diagnostics.
- Verified via `tools/test_window_control.py`, `tools/test_desktop_command_center.py`, and `tools/test_frozen_paths.py`.

# 24/7 OPERATIONS & MONITORING — AYAT × Mark-LVIII

## Service Watchdog & Instance Safety (`core/production_ops.py`)
- **`SingleInstanceGuard`**: PID lockfile (`data_dir()/run/ayat_runtime.pid`) prevents duplicate daemon launches.
- **`ServiceWatchdog`**: Bounded restart policy (`max_restarts_per_hour = 3` with exponential backoff capped at 60s) eliminates crash-loop storms and verifies SQLite `PRAGMA integrity_check` + host resources (`tick()`).
- **`rotate_logs()`**: Rotates logs under `data_dir()/logs/` above `max_bytes` (default `2 MB`, keeping `3` rotations).

## Performance Profiles (`GET/POST /api/ops/profile`)
- `low_resource`: `1` concurrent workflow, local-only preferred, `180` particles, `dprMax=1.0`, reduced motion ON.
- `balanced` (default): `3` concurrent workflows, `420` particles, `dprMax=1.5`.
- `high_performance`: `6` concurrent workflows, `900` particles, `dprMax=2.0`.

## Standalone vs. Desktop-Required Scope
- **Runs Standalone (24/7 Headless / Server / Container)**: FastAPI gateway, Brain/Provider routing, 9-layer SQLite/vector memory, `autonomous_workflows`, Activepieces/MCP integrations, continuous research, proactive checks, Web OS + Mobile dashboard.
- **Requires Active Desktop Runtime**: PyQt6 HUD (`main.py`), `window_control`, GUI `computer_control`, Qt WebView2 browser panel.

## Privacy-Safe Support Bundle
- `GET /api/ops/health` & `GET /api/ops/diagnostic-bundle` export redacted JSON health telemetry with `bundle_sha256` and zero secrets/chats.

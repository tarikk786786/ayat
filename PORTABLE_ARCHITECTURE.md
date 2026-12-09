# PORTABLE ARCHITECTURE & HAL — AYAT × Mark-LVIII

## 1. Shared Core vs. Interface Adapters
- **Portable Intelligence Core** (`core/`): `brain_orchestrator.py`, `conversation_engine.py`, `memory_facade.py`, `event_bus.py`, `permission_broker.py`, `autonomous_runtime.py`, `proactive.py`, `orin_control_plane.py`, `self_engineering.py`, `project_index.py`, `production_ops.py`. Runs identically inside PyQt6 desktop, headless FastAPI server, Docker container (`Dockerfile`), or future SBC/Android API clients.
- **Desktop Adapter**: `main.py`, `ui.py`, `gui/` (`PyQt6`), Windows `computer_control` / `window_control`.
- **Browser / Mobile Adapter**: `dashboard/web/` (`React 18` + `Three.js` -> `dashboard/static/os/`), authenticated `/api/*` + `/ws?token=...`.

## 2. Hardware Abstraction Layer (`core/hardware_hal.py`)
`probe_hardware_hal()` separates driver probing from AI orchestration:
- `microphone` & `speaker`: queried dynamically via `sounddevice`.
- `camera`: probes optional `cv2` driver availability.
- `display` / `power_state` / `network_state`: queried via host OS / `psutil`.
- `touch_input`, `physical_buttons`, `led_indicators`, `sensor_extensions`: explicitly marked `FUTURE_PORTABLE_ADAPTER` (`connected: False`) until embedded/SBC hardware drivers are attached.

## 3. Portable Target Matrix
- **Windows 11 Desktop / Laptop**: Full PyQt6 + computer-use + Web OS support.
- **Linux Server / Docker / SBC (Raspberry Pi 5 / mini-PC)**: Headless brain, FastAPI Web OS, SQLite/vector memory, MCP, Activepieces, proactive routines (Windows-only `window_control` GUI disabled cleanly).
- **Android / Mobile Client**: Connects via HTTPS/WSS + pairing token to the shared FastAPI gateway; does not duplicate brain state locally.

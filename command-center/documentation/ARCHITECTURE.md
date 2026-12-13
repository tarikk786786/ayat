# AYAT Command Center — Architecture

## Overview
AYAT Command Center is a Tauri 2 + Rust + React/TypeScript desktop operating and control environment integrated directly with the AYAT FastAPI backend (`dashboard/server.py` + `core/`).

## Directory Structure
- `desktop/`: Tauri 2 Rust host (`src/lib.rs`, `src/main.rs`, `tauri.conf.json`, `capabilities/default.json`) with system tray, minimize-to-tray, native `sysinfo` hardware probe, and shell detection.
- `frontend/`: Vite + React 18 + TypeScript bundle (`dist/`), also mounted at `/command-center` on the AYAT backend for browser/Playwright verification.
- `native-bridge/`: Dual-mode bridge (`bridge.ts`) switching between Tauri `invoke()` and browser mode.
- `services/`: Typed REST/WebSocket client (`ayatClient.ts`).
- `state/`: Persistent workspace, window geometry, theme, and shortcut store (`store.ts`).
- `components/`: `CommandPalette.tsx` (`Ctrl+K`, `Ctrl+Shift+Space`, `Ctrl+Shift+T`, `Ctrl+Shift+L`, `Escape`) and `WindowManager.tsx` (drag, resize, snap left/right, minimize, maximize, always-on-top, 3 workspaces).
- `modules/`: 12 functional operational modules (`CommandHome`, `AiCommandWindow`, `TerminalCenter`, `FileCodeCenter`, `AgentControlCenter`, `PluginSkillControl`, `DeviceControl`, `VoiceVisionCenter`, `ObservabilityCenter`, `AutomationStudio`, `MemoryKnowledge`, `SecuritySystemCenter`).
- `security/`: Action risk classifier (`permissions.ts`) and security policy documentation.
- `testing/`: Automated API & Playwright E2E acceptance test suite (`test_command_center.py`).

# Test & Verification Matrix (M13–M14)

Verified on branch `integration/ayat-mark-lviii-jarvis` on Windows 11 (`C:\Users\tarik\Desktop\BIRIYANI\Mark-LVIII`) using `.venv\Scripts\python.exe` (Python 3.12.13) and `npm --prefix dashboard/web run build`.

## Passing Verification Suites

| Suite | Scope | Latest Result |
|---|---|---|
| `python -m compileall -q core actions plugins providers memory gui dashboard main.py ui.py` | Bytecode syntax across all Python packages | **PASS** (exit 0) |
| `npm --prefix dashboard/web run build` (`tsc --noEmit && vite build`) | TypeScript typecheck + Vite 5.4.21 bundle to `dashboard/static/os/` | **PASS** (2191 modules transformed, 0 TS errors) |
| `tools/verify_push_ready.py` | Secret-path check + `compileall` + `test_ayat_suite.py` + `npm run build` | **PASS** (`READY: verified for push`) |
| `tools/test_ayat_suite.py` | Branding, emotion, Islamic knowledge, voice router, brain/skills, local providers, ORIN approvals, GUI pages, honesty, evolve, MCP, capability lifecycle, memory facade, dashboard security, FastMCP gateway, frozen paths, always-listening | **PASS** (18/18 checks) |
| `tools/test_foundation_events_permissions.py` | Unified event bus Part L schema + secret redaction + persistent permission broker + migrations 9/10 | **PASS** |
| `tools/test_integration_honesty.py` | Honest DISCONNECTED / DISABLED / UNCONFIGURED status across subsystems | **PASS** |
| `tools/test_conversation_cancellation.py` | Cooperative `threading.Event` turn cancellation + provider fallback cancellation checks | **PASS** |
| `tools/test_brain_and_factory.py` | `TASK_ROUTING_TABLE` (10) + `EXTENDED_TASK_ROUTING` + brain orchestrator factory | **PASS** (4/4) |
| `tools/test_voice_language_contract.py` | Strict Hinglish & Urdu spoken-language contract; Hindi-only / English-only rejected | **PASS** (3/3) |
| `tools/test_voice_pipeline.py` | Voice pipeline ladder, Whisper prompt, diagnostics, strict SAPI locale check | **PASS** (20/20) |
| `tools/test_human_voice_intelligence.py` | Human voice pipeline & benchmark contract | **PASS** (7/7) |
| `tools/test_human_neural_voice.py` | Neural TTS adapters & diagnostics | **PASS** (4/4) |
| `tools/test_voice_e2e_separate_systems.py` | Voice STT/NLU/TTS separated pipeline verification | **PASS** (3/3) |
| `tools/test_voice_always_listening.py` | Always-listening VAD + Playwright multi-turn E2E (synthetic PCM fallback where local `hi-IN` SAPI is absent) | **PASS** (5/5) |
| `tools/test_memory_facade.py` | 9-layer memory facade, semantic TF-IDF retrieval, conflict/duplicate detection, Fernet encryption, export, purge | **PASS** (6/6) |
| `tools/test_agent_presence.py` | ORIN agent presence board (`idle` and `waiting` states) | **PASS** |
| `tools/test_plugin_catalog.py` | Plugin catalog discovery (`activepieces_gateway`, `companion_checkin`, `jarvis_status`) | **PASS** |
| `tools/test_capability_lifecycle.py` | Skill/capability state machine + evidence gates | **PASS** (4/4) |
| `tools/test_mcp_client_manager.py` | Real stdio & HTTP MCP client connection + tool invocation (`ayat-echo`) | **PASS** (4/4) |
| `tools/test_fastmcp_gateway.py` | FastMCP 4 gateway discovery, auth RBAC, approvals, async tasks, ASGI mount | **PASS** (6/6) |
| `tools/test_activepieces_gateway.py` | Activepieces catalog, classifier, fail-closed approvals, webhook secret | **PASS** (8/8) |
| `tools/test_integration_providers.py` | Multi-provider registry (`activepieces`, `open_connector`, `nango`, `composio`) | **PASS** (6/6) |
| `tools/test_connector_ecosystem.py` | Connector ecosystem APIs & Playwright E2E (0 console/page errors) | **PASS** |
| `tools/test_smart_home_and_marketplace.py` | Smart home + API marketplace APIs & Playwright E2E (0 console/page errors) | **PASS** |
| `tools/test_self_engineering_and_research.py` | AST broken/optional import scan, dead imports, 0 high security findings, perf telemetry, 3-mode self-improvement gate, weekly research digest | **PASS** |
| `tools/test_desktop_startup.py` | PyQt6 `QT_QPA_PLATFORM=offscreen` `JarvisUI` + `MainWindow` startup across 33 stack pages & `set_web_os_url` | **PASS** |
| `tools/test_runtime_unification.py` | Zero missing FE/BE API routes (all 92 routes matched), `/api/islamic`, unified `/api/logs`, real-time `/ws` event bus broadcast, incremental project index & `self-heal` | **PASS** |
| `tools/test_prompt4_workflows.py` | Prompt 4 Acceptance Workflows A–F (Research, Self-analysis sandbox patch, Skill creation, Provider fallback, Persistent workflow checkpoint/resume, Proactive quiet-hours notifications) | **PASS** (6/6) |
| `tools/test_prompt5_production.py` | Prompt 5 Acceptance checks (DB backup/PRAGMA/corrupt reject/restore/prune, 24/7 watchdog bounded restarts, PID lock, log rotation, HAL honesty, updater check, privacy-safe diagnostic bundle, `/api/ops/*` auth) | **PASS** |
| `tools/test_ayat_evolve.py` | AYAT Evolve capability map, scoring/license rejection, local cycle | **PASS** (4/4) |
| `tools/test_desktop_command_center.py` | Desktop services + Playwright floating Terminal & Logs windows (0 console/page errors) | **PASS** |
| `tools/test_web_3d_os.py` | Playwright E2E on `/os/` + 1280x800 & 390x844 overflow checks (0 console/page errors) | **PASS** |
| `tools/test_ayat_complete_os.py` | Full backend APIs + Playwright OS navigation across all tabs & floating windows (0 console/page errors) | **PASS** |
| `tools/test_ayat_intelligence_plugins_persona.py` | Female persona lock (honest `NO_TTS_ENGINE` on host without `hi-IN`/`ur-IN` TTS) + Playwright plugin center (0 console errors) | **PASS** |
| `tools/test_companion_portrait.py` | Procedural companion portrait & fallback checks | **PASS** |
| `tools/test_desktop_browser_embed.py` | Honest `try_create_qt_webview()` fallback when `qtwebview2` is missing | **PASS** |
| `tools/test_desktop_paths.py` | `core/paths.py` source vs `AYAT_DATA_DIR` vs frozen `%LOCALAPPDATA%` paths | **PASS** |
| `tools/test_frozen_paths.py` | Frozen path separation & desktop browser probe | **PASS** |
| `tools/test_packaging_spec.py` | `packaging/ayat.spec`, PowerShell build/smoke scripts & CI workflow validation | **PASS** |
| `tools/test_screen_matrix.py` | Dual-surface Web OS + PyQt6 32-page cockpit + persona/auth honesty | **PASS** |
| `tools/test_goal_requirements.py` | Requirements 1–8 audit on Windows host | **PASS** |
| `tools/test_listen_command_speak_smoke.py` | Hinglish NLU -> `jarvis_status` -> honest TTS / `NO_TTS_ENGINE` -> lip-sync ladder + `SupportOrb` wiring | **PASS** |

## Known Environment-Gated / Failing / Not-Run Checks

1. **`tools/test_window_control.py` (3 FAILED / 18 PASSED)**: `focus` failed under non-interactive Windows background execution due to OS foreground window lock; the 2 simulated multi-monitor bounds assertions failed on this single-monitor host.
2. **Audio & Speech Hardware (`NO_TTS_ENGINE`)**: Local Windows host only has `Microsoft Zira Desktop` / `Microsoft David Desktop` (`en-US`) and lacks installed `hi-IN`/`ur-IN` SAPI packs, `edge-tts`, or running `VEXYL-TTS`. Live Hinglish/Urdu spoken synthesis and cloud Gemini quota (`429 RESOURCE_EXHAUSTED` observed during live test calls) require user credentials / voice packs.
3. **Packaged Windows EXE Smoke (`packaging/build_windows.ps1` / `packaging/smoke_windows.ps1`)**: Packaging specs and CI workflow passed static validation (`test_packaging_spec.py`), but full PyInstaller EXE compilation & interactive `qtwebview2` embed were **NOT RUN** on this host.

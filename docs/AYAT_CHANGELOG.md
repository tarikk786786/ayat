# AYAT Changelog

## Unreleased — Continuous Always-Listening, Audible Female TTS & Barge-In Repair (`cursor/phase-zero-to-e-sync`, 2026-12-09, Asia/Calcutta)

### Fixed & Added
- Rebuilt browser Always Listening voice loop (`dashboard/web/src/components/ConversationPanel.tsx`) around persistent `MediaStream` + `AudioContext` VAD segmentation, automatic multi-turn resume without re-clicking the mic button, synchronous Web Audio `decodeAudioData` + `AudioBufferSourceNode` + `AnalyserNode` playback, echo cooldown (`320ms`), barge-in interruption, explicit TTS/mic error diagnostics strip, and separate Push-to-Talk mode.
- Fixed TTS fallback dictionary unpacking (`providers.tts_sarvam.synthesize` / `providers.tts_azure.synthesize`), localhost `trust_env=False` proxy bypass in `providers/tts_vexyl.py`, `<250`-byte silence rejection + uncertainty metrics in `core/voice_pipeline.py`, and honest `wake_phrase_label()` reporting in `dashboard/server.py` (`/api/wake/status`) and `main.py`.
- Added automated backend, real Windows audio hardware (`sounddevice` physical mic + speaker stream + SAPI `Microsoft Zira Desktop`), and Playwright multi-turn Always-Listening E2E suite in `tools/test_voice_always_listening.py`, wired into `tools/test_ayat_suite.py` (18/18).

## Unreleased — Dashboard Auth/WS/TLS Fix, Desktop EXE Paths & TestSprite QA (`cursor/phase-zero-to-e-sync`, 2026-12-09, Asia/Calcutta)

### Fixed & Added
- Fixed AYAT Remote Companion dashboard (`dashboard/static/app.html`, `dashboard/server.py`, `ayat_launcher.py`):
  - Replaced hardcoded `__IP__:__PORT__` (`192.168.29.65:8000`) with request/location host (`127.0.0.1:8765`), dynamic WebSocket protocol (`ws:`/`wss:`), and explicit port-bind error logging.
  - Added `/api/bootstrap` and `/api/session/check` exposing `dashboard_https`, `encryption_required`, `authenticated`, and `face_lock_active`; stopped enabling `AES-GCM` over plain HTTP on `127.0.0.1` (`NO ENC` shown honestly until HTTPS/TLS is active).
  - Implemented explicit WebSocket connection state machine (`Connecting`, `Connected`, `Reconnecting`, `Disconnected`, `Auth Required`, `Face Lock`), locking inputs while disconnected, bounded exponential backoff (`1s -> 15s`) + manual `RECONNECT` button, `/login?reason=expired` redirect on `4001`/`4003`/`1008` or invalid token, and HTTP `423 FACE_LOCK_ACTIVE` refusal when `core.inputlock.held()` is active.
- Implemented Desktop EXE ADR-EXE-1..6 (`docs/AYAT_DESKTOP_EXE_PLAN.md`, `core/paths.py` frozen `%LOCALAPPDATA%\AYAT\` writable `data_dir()` vs `_MEIPASS` `resource()`, `core/desktop_browser.py` WebView2 probe, `tools/test_frozen_paths.py`, and `AYAT.spec` `pathex` fix so all `core.*` & `actions.*` bundle into `AYAT.exe`).
- Added TestSprite CLI + Playwright + HTTP/ASGI load QA harness (`testsprite.config.json`, `tools/run_testsprite_qa.py`) executing in isolated `AYAT_DATA_DIR` without leaking real credentials.
- Added PyQt6 `BrowserPage` (`gui/pages.py`, `gui/window.py`) backed by `core/desktop_browser.py` WebView2 honest runtime probe; expanded `core/brain_orchestrator.py` `PROVIDER_REGISTRY` to 17 providers (adding Mistral AI, xAI Grok, Cerebras, Together AI, Fireworks AI, SambaNova) plus `/api/brain/discover` live model discovery; wired `Discover Models`, skill `Smoke Test`, and live MCP `Connect`/`Disconnect` buttons in React (`App.tsx`, `OsWorkspaces.tsx`); recorded verified matrix in `docs/AYAT_MASTER_COMPLETION_AUDIT.md`.

## Unreleased — FastMCP 4 Central AI Tool & API Connectivity Gateway (`cursor/phase-zero-to-e-sync`, 2026-12-09, Asia/Calcutta)

### Added & Connected
- Added central FastMCP 4 gateway (`core/mcp/gateway.py`, `fastmcp>=4.2,<5`, `mcp>=1.9,<3`) mounting modular `FastMCP` domain servers (`core`, `memory`, `browser`, `agents`, `actions`, `plugins`, `ext`) behind one unified tool registry and `AyatGatewayMiddleware`.
- Enforced middleware authentication, agent-role RBAC (blocking web agents such as `researcher` from private `memory_*` discovery/invocation), fail-closed two-step server-bound approvals (`approval_id` bound to tool + arguments SHA-256), bounded retries with backoff, timeouts, task progress/cancellation, and observability logging (`core.backend_intelligence`, `core.desktop_services`, `core.event_bus`).
- Mounted FastMCP 4 streamable-HTTP ASGI app at `/mcp-gateway` with lifespan management & Bearer token auth alongside `/api/gateway/*` REST + SSE endpoints in `dashboard/server.py`, and synced newly connected external MCP tools automatically into `ext`.
- Wired `core/brain_orchestrator.py`, `core/tasks/tools.py`, `main.py` Live fallback execution, `dashboard/web/src/components/PluginCenterPanel.tsx` (`0. FastMCP Gateway` tab), and `command-center/services/ayatClient.ts` typed gateway client methods.
- Added integration & HTTP/ASGI test suite `tools/test_fastmcp_gateway.py` (6/6) wired into `tools/test_ayat_suite.py` (`test_fastmcp_gateway_suite`).

## Unreleased — Phase Zero→E Unification, Windows Launcher & OS Polish (`cursor/phase-zero-to-e-sync`, 2026-12-09, Asia/Calcutta)

### Added & Unified
- Synced upstream `main@1771e7a` Phase Zero→E subsystems onto local branch: `core/mcp/client_manager.py` (with Windows loopback proxy bypass `trust_env=False` for `127.0.0.1`), `core/capability_lifecycle.py`, `core/skill_smoke.py`, `core/memory_facade.py`, `core/prompt_context.py`, `core/evolve/*`, `core/human_voice/*`, `dashboard/web/src/visual/*`, `EvolvePanel.tsx`, and `MediaRecorder` → `/api/voice/transcribe` multilingual Whisper STT.
- Unified `core/migrations.py` schema (`0006_perception_and_privacy`, `0007_universal_connectors`, `0008_ayat_evolve`) using headless-safe `core.paths.data_dir()`.
- Replaced `gui.theme.BASE_DIR` imports in `core/ayat_intelligence.py`, `core/command_center_api.py`, and `core/plugin_center.py` with `core.paths.data_dir()`.
- Added two-step server-bound approval for custom connector creation (`/api/connectors/build/prepare` → `/api/connectors/build/{approval_id}/approve`), keeping `/api/connectors/build` fail-closed (`approved=False`) and protected by `_reject_cross_site`.
- Added persistent session store (`config/sessions.json`, git-ignored), PIN unlock recovery on `401`, `Cache-Control: no-store` on entry HTML, non-overlapping floating window bounds (`y >= 232`, `topZ >= 60`), per-workspace section memory, and Windows `AYAT.exe` (`ayat_launcher.py`, `AYAT.spec`, `install_ayat_exe.ps1`) with headless `logs/ayat_launcher.log` redirection.
- Wired `test_dashboard_security_and_session_gates` into `tools/test_ayat_suite.py` (15/15).

## Unreleased — Phase E intelligence + Capability Center skills UI (2026-12-09, Asia/Calcutta)

### Added
- `core/memory_facade.py` — cross-domain retrieve with provenance; approved personal writes
- `core/prompt_context.py` — shared memory + specialist routing context builder
- TaskEngine profiles: `agents/executor.md`, `companion.md`, `monitor.md`
- ORIN map: VESK→executor, KIRA→companion, DASH→monitor (LUMA/LOOP still honest `general`)
- APIs: `/api/memory/retrieve`, `/api/context/shared`, agents `profile_map`
- Capability Center **Skills** tab with smoke **Test** + lifecycle state display
- Suite: `tools/test_memory_facade.py`
- Web `conversation_engine` injects shared routing+memory into the system prompt (default agent KIRA)
- Desktop Live `_build_config` uses shared context with **legacy** `format_memory_for_prompt` preserved

### Merged
- PR #3 landed on `main` (`becd843`). PRs #1/#2 conflict with tip and are superseded functionally (close when token allows).

## Unreleased — Phase D MCP client MVP (2026-12-09, Asia/Calcutta)

### Added
- `core/mcp/client_manager.py` — official MCP SDK stdio handshake (`initialize` + `tools/list` + `tools/call`)
- `tools/mcp_echo_server.py` — local echo fixture for protocol tests
- Dashboard APIs: `/api/mcp/{id}/connect|disconnect|tools|call` with Sec-Fetch-Site guard on mutating routes
- Suite gate: `tools/test_mcp_client_manager.py` (wired into `test_ayat_suite.py`)
- Dependency: `mcp>=1.9,<2`
- `core/skill_smoke.py` + real `smoke_test_skill()` probe invoke (`SMOKE_PASSED` / `NO_RUNTIME`)
- Fixture skill `skills/ayat_echo_smoke` (+ islamic/telemetry smoke probes)
- `core/capability_lifecycle.py` evidence-backed state machine + `/api/capabilities/*`
- Suite gates: skill smoke invoke + lifecycle tests
- MCP HTTP transport: streamable-http + SSE clients; echo fixture `--transport streamable-http`

### Honesty rules
- Catalogue rows stay REGISTERED/INTERNAL until a real handshake succeeds in this process
- CONNECTED is a live overlay, not a durable DB claim across restarts
- Risk-looking tool names require explicit `approved: true` per call
- Skill Test never claims execution without an allowlisted smoke probe
- `HEALTH_CHECKED` requires `smoke_ok` evidence from a real invoke

## Unreleased — Phase Zero + Phase C (2026-12-09, Asia/Calcutta)

### Added (Phase Zero)
- Full architecture/audit doc set under `docs/AYAT_*.md`
- `docs/audit-baseline/` evidence (suite logs, SHA)
- Hermes / InfiniBot adaptation blueprints + runtime audit plan (from repair branch)

### Changed (Phase C — core unification)
- `brain_orchestrator`: keyless local Ollama/LM Studio in provider chain; `OLLAMA_BASE_URL` / `OLLAMA_MODEL`
- `conversation_engine`: honor local-only mode, saved local model, active provider preference
- `orin_control_plane`: classify action+title; fail-closed unknown actions; `approve_task`, runtime link + status sync; collision-resistant IDs
- `dashboard/server.py`: ORIN→TaskEngine dispatch; ignore client `approved` on create; fail-closed smart-home/terminal/capability routes; live task status sync
- Branding: README + setup identity → AYAT (upstream attribution retained)
- Tests: `test_local_provider_chain`, `test_orin_approval_and_runtime_link`

### Follow-up after deep audits
- Capability Center no longer hardcodes `approved: true`
- Auto-login copy → AYAT
- Chat records orchestrator route suggestions on the event bus
- `docs/AYAT_AUDIT_FOLLOWUPS.md` captures agent findings vs Phase C status

### Visual Experience Engine V1
- Curated GitHub effects catalogue → `docs/AYAT_FRONTEND_EFFECTS_REGISTER.md`
- Architecture → `docs/AYAT_VISUAL_EXPERIENCE_ENGINE.md`
- `dashboard/web/src/visual/*`: tokens, quality tiers, Zustand store, custom ParticleOrb
- Core mode uses state-driven particle sphere (no tsParticles/Vanta install)
- ECO/BALANCED/HIGH particle budgets; brand motion CSS tokens
- Web build verified (`npm run build`)

### E2E integration audit pass
- Real automation executor (`notify` / `obsidian` / `orin_task`); unsupported fails honestly
- MCP status honesty (REGISTERED/INTERNAL; no fake ACTIVE/CONNECTED)
- Skill smoke test reports dependency/doc checks without claiming tool execution
- Multilingual dashboard mic via MediaRecorder + cached Whisper (`faster-whisper` dep)
- Settings UI wired to `/api/settings` (local-only)
- Removed unused LivingCoreMesh; documented orphan `llm_client`
- Report: `docs/AYAT_E2E_INTEGRATION_AUDIT.md`
- Suite includes honesty + Human Voice Intelligence gates via `test_ayat_suite.py`

### Git change management
- Protocol: `docs/AYAT_GIT_CHANGE_MANAGEMENT.md`
- Push gate: `tools/verify_push_ready.py` (compileall + suite + conditional web build; secret-path scan; no force-push)
- Branch tip tracked on `cursor/master-audit-architecture-705a` → `origin` (verified equal after each push)

### Orphan / disconnect follow-up
- MCP UI + schema honesty; desktop MCP page uses `ayat_store`
- Headless-safe `core.paths` for store/ORIN/skills/conversation (no Qt import)
- Shared ORIN→TaskEngine dispatch with NOVA→researcher mapping
- Automation `orin_task` dispatches when allowed, else `TASK_AWAITING_APPROVAL`
- `secretstore.protect` fail-closed; `action_loader` calls `validate_tool_permission`

### Human Voice & Emotional Intelligence (Phase 1)
- Architecture: `docs/AYAT_HUMAN_VOICE_INTELLIGENCE.md`
- Façade `core/human_voice/` (adapters, language intel, emotion layers, personality, prosody, memory, observability, benchmark scaffold)
- Conversation turns expose `primary_emotion` + language/personality context
- APIs: `/api/voice/intelligence`, `/analyze`, `/personality`
- Voice Studio UI: personality, analyze panel, honest STT/VAD labels
- No blind install of Bolo/Pipecat/LiveKit/SenseVoice as primaries

### Specialist audio tools (adapters)
- Silero VAD, DeepFilterNet, openWakeWord, pyannote.audio, WhisperLiveKit registered with GitHub links
- Modules: `vad_silero`, `denoise`, `diarization`, `streaming_asr`, `specialists`
- openWakeWord UX phrase “Hey Ayat” (`hey_jarvis` fallback until custom model in `config/models/wake/`)
- Optional Silero refine in PipelineEngine via `AYAT_SILERO_VAD=1`
- API: `/api/voice/specialists` · Voice Studio specialist panel

### AYAT Evolve Phase 1
- Architecture: `docs/AYAT_EVOLVE.md`
- `core/evolve/`: discovery (GitHub/HF/npm/PyPI/HN/arXiv + honest unavailable sources), scoring, capability map, Level-1 pipeline, SQLite store
- APIs: `/api/evolve/status|candidates|runs|run|decide`
- Web OS **Evolve** panel (run cycle, review, approve-for-sandbox / reject)
- Autonomy Level 1 only — no production installs or silent code changes

### Still open
- MCP remains registry-only (no full protocol SDK client)
- Most specialists still fall back to TaskEngine `general` (honest note recorded)
- Vocal emotion / diarization / sound-event models deferred
- Bolo / Pipecat / LiveKit as optional adapters only (not installed)
- LiteLLM / LangGraph / vector memory not introduced (by design)
- Windows Live + Playwright E2E + consented Voice Benchmark fixtures pending
- P1 orphan modules catalogued, not mass-deleted
- Draft PRs `#1` / `#2` remain open on older tips; this branch absorbed their intents via adaptation, not tip ancestry

### Next
- Drive optional Silero VAD; sticky language across turns
- Optional Bolo/Pipecat/LiveKit adapters behind interfaces
- Consent-based speaker profiles + Voice Benchmark fixtures
- VXE V2: Motion + XYFlow + ECharts (selective)
- Windows Live + Playwright E2E verification

## Sync record
| When (Asia/Calcutta) | Branch | Tip | Gates | Remote |
|---|---|---|---|---|
| 2026-12-09 00:40 IST | `cursor/master-audit-architecture-705a` | `78a246b` (gate) → branch tip on origin | verify_push_ready PASS (9/9 + web build) | origin MATCH after each push |

## Prior
- `3c52bfa` — feat(ayat): complete AYAT OS backend, voice pipeline, 3D avatar & web workspace

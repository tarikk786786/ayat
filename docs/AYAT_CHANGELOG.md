# AYAT Changelog

## Unreleased — Jarvis OS + girlfriend companion cockpit (2026-12-09, Asia/Calcutta)

### Added
- `docs/AYAT_JARVIS_PERSONAL_OS_PLAN.md` — Jarvis-class personal OS plan with AYAT girlfriend identity
- `docs/AYAT_SCREEN_COMPLETION_REPORT.md` + `docs/AYAT_INTEGRATION_COMPLETION_REPORT.md`
- `/api/plugins` + web `PluginsPanel` + gui `PluginsPage`; plugins `companion_checkin`, `jarvis_status`
- gui `OrganisationOfficePage` (depts/kanban/delegate) dual-surface with web Office
- Personality profile `girlfriend` (default); prompt `[RELATIONSHIP]` + stronger companion agent brief
- Suites: `tools/test_plugin_catalog.py`, `tools/test_screen_matrix.py`

## Unreleased — Human listen / speak fix (web + EXE) (2026-12-09, Asia/Calcutta)

### Fixed
- Speak path no longer dies on Sarvam/Azure dict payloads or silent VEXYL offline → robotic SAPI-only
- Dashboard audio playback now respects `mp3`/`wav` MIME from `/api/voice/synthesize`
- Desktop Voice page preview uses the same neural ladder as WebView (not pyttsx3)

### Added
- `providers/tts_edge.py` — free Microsoft Edge neural Indian female voices (`hi-IN-SwaraNeural`, …)
- `providers/tts_openai.py` — OpenAI/ChatGPT-class TTS (`nova`/`shimmer`) + Whisper API STT fallback
- Conversation mic: Chrome/Edge **Web Speech** live listen + MediaRecorder → Whisper/OpenAI backup
- Speak ladder: VEXYL → Sarvam → Azure → OpenAI → **Edge neural** → SAPI last resort
- `edge-tts` in `requirements.txt`; suite `tools/test_human_neural_voice.py`

## Unreleased — Premium motion (web + EXE) (2026-12-09, Asia/Calcutta)

### Added
- `motion` + `@formkit/auto-animate` — panel stagger, section fade, list transitions
- `visual/SupportOrb.tsx` + `gui/support_orb.py` — VoiceOrbs-style compact audio-reactive orb (header + Command Center)
- `gui/motion_fx.py` — Qt page fade-in honouring LOOK.motion for desktop EXE

### Changed
- Command Center / AI Office use Motion + AutoAnimate; companion remains a bounded cell

## Unreleased — Dual-surface desktop EXE foundations (2026-12-09, Asia/Calcutta)

### Added
- Dual-surface agent rule in `AGENTS.md` (every user-facing change must land in `gui/` as well as web/API)
- `docs/AYAT_DESKTOP_EXE_PLAN.md` — PyQt6 + WebView2 EXE plan (no Electron)
- `core/desktop_browser.py` — honest WebView2 / Playwright automation probes
- Desktop pages: **Built-in Browser** + **Web OS Host** (`gui/pages.py`, nav in `gui/window.py`)
- `GET /api/desktop/status` + Web OS **Desktop Host** panel (`dashboard/web`)
- Frozen writable roots via `core.paths` → `%LOCALAPPDATA%/AYAT` (+ `AYAT_DATA_DIR`)
- Suite: `tools/test_desktop_paths.py`

### Changed
- `memory/config_manager.py` + `memory/memory_manager.py` use `core.paths.data_dir()`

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

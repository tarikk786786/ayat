# AYAT — Current Feature Matrix (Evidence-Based)

**Baseline:** `main` @ `3c52bfa` (historical audit snapshot; not a live status report for later branches).

**Current upgrade branch note:** use `docs/AYAT_OPEN_SOURCE_UPGRADE_RESEARCH.md`, `docs/AYAT_AGENT_HANDOFF_PROTOCOL.md` (where available) and the latest CI/PR evidence for current changes. Re-audit source before changing any status; do not assume this historical matrix describes the current branch.  
**Status codes:** `WORKING_VERIFIED` · `WORKING_WITH_LIMITATIONS` · `PARTIALLY_IMPLEMENTED` · `UI_ONLY` · `MOCKED` · `DISCONNECTED` · `BROKEN` · `NOT_IMPLEMENTED`

Legend for evidence: **T** = automated test observed in this audit · **S** = source-traced · **D** = docs claim only

| Feature | Status | Entry points | Key files | APIs / DB | Tests | Gap / action |
|---|---|---|---|---|---|---|
| Desktop Gemini Live voice session | WORKING_WITH_LIMITATIONS | `main.py` | `providers/engine_pipeline.py`, `ui.py` | Live session | Desktop not run here | Preserve; keep as distinct transport |
| Web chat conversation | WORKING_WITH_LIMITATIONS | ConversationPanel → `/api/chat` | `conversation_engine.py`, `brain_orchestrator.py` | `conversations`, `messages` | suite + brain tests (T) | Unify context/memory; fix local Ollama |
| Local companion fallback | WORKING_VERIFIED | `chat_turn` when no LLM | `conversation_engine.py` | — | S | Keep as honest offline path |
| Brain task routing table | WORKING_WITH_LIMITATIONS | `/api/brain/route`, chat | `brain_orchestrator.py` | — | brain_and_factory (T) | Routing selects preferred names; provider chain may not match |
| Local Ollama in provider chain | BROKEN (main) | `build_provider_chain` | `brain_orchestrator.py` | env | S; fixed on PR #1 | Port PR #1 fix |
| Emotion engine | WORKING_VERIFIED | `/api/emotion/analyze`, chat | `emotion_engine.py` | — | suite (T) | — |
| Islamic knowledge | WORKING_VERIFIED | chat local path, actions | `islamic_knowledge.py` | — | suite (T) | — |
| Voice router / TTS synthesize | WORKING_WITH_LIMITATIONS | `/api/voice/synthesize` | `voice_router.py`, `voice_pipeline.py`, `providers/tts_*` | — | voice_pipeline 20/20 (T) | External keys optional; falls back |
| Web mic STT (browser en-IN) | WORKING_WITH_LIMITATIONS | ConversationPanel | `ConversationPanel.tsx` | — | S | Weak for Hindi/Urdu; PR #2 better |
| Whisper transcribe API | PARTIALLY_IMPLEMENTED | `/api/voice/transcribe` | `voice_pipeline.py` | — | S | Not default mic path on main |
| Pronunciation dictionary | WORKING_VERIFIED | TTS normalize | `pronunciation.py` | — | pronunciation (T) | — |
| Audio device intelligence | WORKING_WITH_LIMITATIONS | `/api/audio/status` | `audio_intelligence.py` | — | FAIL in VM (no devices) | Needs real hardware |
| 3D avatar web | WORKING_WITH_LIMITATIONS | App / AyatCore3D | `AyatCore3D.tsx` | — | npm build claimed in ledger; not re-run here | GPU neural blendshapes N/A |
| Desktop GUI 15 pages | WORKING_VERIFIED | `gui/pages.py` | `gui/window.py` | — | suite gui test (T) | — |
| Backend observability | WORKING_WITH_LIMITATIONS | `/api/observability/*` | `backend_intelligence.py` | in-memory traces | brain endpoints (T) | Ring buffer only |
| Terminal / news / devices | WORKING_WITH_LIMITATIONS | `/api/terminal/run`, news, devices | `desktop_services.py` | event logs | Playwright suites not run here | Client `approved` trust on main |
| Smart home control | WORKING_WITH_LIMITATIONS | `/api/smarthome/*` | `smart_home.py` | smarthome_* tables | needs HA + Playwright | Client `approved` |
| Music studio | WORKING_WITH_LIMITATIONS | `/api/music/*` | `music_studio.py`, MusicStudio.tsx | favorites | not fully run | Optional providers |
| API marketplace | PARTIALLY_IMPLEMENTED | `/api/marketplace/*` | `api_marketplace.py` | — | S | Verify vs execute |
| Capability discover/adapt | PARTIALLY_IMPLEMENTED | `/api/capabilities/*` | `capability_*.py` | skills/ | voice_and_capabilities (needs PW) | Manifest ≠ installed runtime |
| Skill create/toggle/rollback | PARTIALLY_IMPLEMENTED | `/api/skills/*` | `capability_factory.py` | skills/*.json | brain_and_factory (T) | Writes files; “test” is READY check |
| MCP registry | MOCKED / DISCONNECTED | `/api/mcp` | `ayat_store.py` | `mcp_servers` | complete_os asserts list | No protocol client |
| ORIN agent list UI | UI_ONLY / PARTIALLY_IMPLEMENTED | `/api/agents` | `orin_control_plane.py` | — | S | Metadata only |
| ORIN task create | PARTIALLY_IMPLEMENTED | `/api/tasks` | `orin_control_plane.py` | `tasks` | S | Records only; trusts client approved |
| ORIN task approve | DISCONNECTED | `/api/tasks/{id}/approve` | `dashboard/server.py` | status UPDATE | S | No TaskEngine dispatch |
| TaskEngine background tasks | WORKING_WITH_LIMITATIONS | desktop `ensure()`, actions | `core/tasks/*` | `memory/tasks/` | S | Not wired to dashboard |
| Automations create/list | PARTIALLY_IMPLEMENTED | `/api/automations` | `ayat_store.py` | `automations` | S | Storage works |
| Automations run | MOCKED | `/api/automations/{id}/run` | `server.py` | last_run + notification | S | Must execute action_json |
| Long-term personal memory | WORKING_WITH_LIMITATIONS | `/api/memory`, desktop tools | `memory_manager.py` | `long_term.json` | S | Not full multi-domain memory |
| Conversation memory | WORKING_VERIFIED | conversations APIs | `ayat_store.py` | messages | S | — |
| Obsidian vault sync | WORKING_WITH_LIMITATIONS | `/api/obsidian/sync` | `orin_control_plane.sync_obsidian_vault` | markdown files | S | Write-only helper |
| Event bus | WORKING_WITH_LIMITATIONS | publish/list | `event_bus.py` | `system_events` | S | Not full OTel/Langfuse |
| Wake word | PARTIALLY_IMPLEMENTED | desktop settings | `wake_word.py` | — | S | Optional; not always-on web |
| Browser automation | PARTIALLY_IMPLEMENTED | `actions/browser_control.py` | Playwright-oriented actions | — | window/browser tests partial | Need single primary approach |
| Computer control | PARTIALLY_IMPLEMENTED | `actions/computer_control.py`, `window_control.py` | — | — | window_control tool exists | Sandbox + approvals |
| Plugins system | WORKING_WITH_LIMITATIONS | plugin_loader | `plugins/_template.py` | — | S | Loader ready; no real plugins shipped |
| Branding AYAT | PARTIALLY_IMPLEMENTED | theme/bible | readme still MARK LVIII | — | branding suite checks theme | Align README/setup |
| LiteLLM gateway | NOT_IMPLEMENTED | — | — | — | — | Evaluate in Phase Two |
| Real MCP SDK client | NOT_IMPLEMENTED | — | — | — | — | Phase Six |
| Vector/graph memory (Qdrant etc.) | NOT_IMPLEMENTED | — | — | — | — | Optional after SQLite contract |
| LangGraph orchestration | NOT_IMPLEMENTED | — | — | — | — | Prefer existing runtime first |
| Temporal / Trigger.dev | NOT_IMPLEMENTED | — | — | — | — | Only if durability gap proven |

## Dashboard section map (web)

| UI section / window | Backend wiring | Honesty |
|---|---|---|
| Live Assistant / Conversation | `/api/chat`, voice synthesize | Real chat path |
| Brain | `/api/brain/status`, `/api/models` | Real status objects; models may be aspirational |
| Voice Studio | diagnostics/stack APIs | Real status; engines optional |
| Memory | `/api/memory` | JSON store |
| Agents & Tasks | `/api/agents`, `/api/tasks` | Agents metadata; tasks not executed |
| Skills | `/api/skills` | Manifest lifecycle |
| Discovery / Capability Center | discover/adapt APIs | Partial |
| MCP & Auto | `/api/mcp`, `/api/automations` | Registry + mocked run |
| Files | workspace/file APIs | Real local FS scoped |
| Settings / Security / Backup | settings + backup | Real config/backup helpers |
| Terminal / News / Logs / Devices | desktop_services APIs | Real with OS limits |
| Music / Smart Home / Marketplace | respective APIs | External deps |
| Backend Intel | observability APIs | Real traces/routes |

## Specialist agents (logical vs runtime)

| Agent ID | Declared role | Runtime worker? |
|---|---|---|
| ORIN | Coordinator | No — SQLite + policy only |
| NOVA | Research | No (TaskEngine has `researcher.md` unused by ORIN) |
| VESK | Execution | No |
| LUMA | Vision | No (name conflicts with Bible “memory” naming in user brief) |
| KIRA | Personal AI | No |
| DASH | Monitoring | No |
| LOOP | Automation | No — automation run is mocked |

# AYAT × Mark-LVIII — Master Unified Architecture

**Status:** Active Integration Blueprint (`M0–M14`)  
**Identity:** AYAT (*"Your world, understood."*) — Created by Tarik Islam, built on the open-source architecture of [FatihMakes/Mark-LVIII](https://github.com/FatihMakes/Mark-LVIII) (`CC BY-NC 4.0`).

---

## 1. Architectural Principle: One Brain, Multiple Synchronized Surfaces

Desktop (`PyQt6` HUD + `main.py` Live session), Web OS (`dashboard/web/`), Mobile/Companion (`dashboard/static/app.html`), Tauri Command Center (`command-center/`), and future portable clients all talk to **one headless backend intelligence layer** over authenticated HTTP/WebSocket and local Python calls — never separate disconnected assistants.

```mermaid
flowchart TB
  subgraph Clients["Synchronized Surfaces (No Business Logic Silos)"]
    QT["Desktop PyQt6 HUD (gui/ + ui.py)"]
    LIVE["Desktop Voice Loop (main.py)"]
    WEB["Web 3D OS & Command Center (dashboard/web/)"]
    MOB["Mobile Companion (/app /login)"]
    TAURI["Tauri Command Center (command-center/)"]
  end

  GW["Unified API & WS Gateway (dashboard/server.py + core/mcp/gateway.py)"]
  EVT["Unified Event Bus (core/event_bus.py + system_events)"]
  SEC["Security & Permission Broker (core/permission_broker.py + secretstore.py)"]

  subgraph Brain["AYAT Intelligence Core"]
    CONV["Conversation & Context (core/conversation_engine.py + prompt_context.py)"]
    ORCH["8-Brain & 17-Provider Router (core/brain_orchestrator.py + core/gemini.py)"]
    EMO["Companion & Emotion Engine (core/emotion_engine.py + core/persona.py)"]
    MEM["9-Layer Memory Engine (core/memory_facade.py + memory_manager.py + ayat_store.py)"]
  end

  subgraph VoiceVXE["Voice & Visual Experience"]
    VOICE["Voice Engine (voice_router + voice_pipeline + human_voice + stt/tts)"]
    VXE["VXE & Avatar (AyatCore3D + Portrait + VRM + SupportOrb + gui/portrait)"]
  end

  subgraph Execution["Agents, Tools, MCP & Automation"]
    AGENT["Unified Agent & Task Runtime (orin_control_plane + core/tasks/*)"]
    TOOLS["Skills, Plugins & FastMCP 4 (skill_registry + plugin_catalog + mcp/*)"]
    CONN["Unified Integration Hub (core/integrations/* + connector_ecosystem)"]
    CU["Computer Use & Automation (actions/* + desktop_browser + desktop_services)"]
    EVOLVE["Self-Engineering & Research (ayat_intelligence + core/evolve/*)"]
  end

  QT --> GW
  LIVE --> CONV
  LIVE --> VOICE
  WEB --> GW
  MOB --> GW
  TAURI --> GW

  GW --> SEC
  GW --> CONV
  GW --> VOICE
  GW --> AGENT
  GW --> TOOLS
  GW --> CONN
  GW --> EVOLVE

  CONV --> ORCH
  CONV --> EMO
  CONV --> MEM
  ORCH --> EVT
  VOICE --> EVT
  AGENT --> TOOLS
  AGENT --> CU
  TOOLS --> SEC
  CU --> SEC
  CONN --> SEC
  VOICE --> VXE
  EVT --> GW
```

---

## 2. Logical 23-Layer Responsibility Map (Modular Monolith)

| # | Logical Layer | Authoritative Module(s) | Storage / State |
|---|---|---|---|
| 1 | Desktop Shell | `ui.py`, `gui/window.py`, `gui/pages.py`, `gui/ops_pages.py`, `ayat_launcher.py` | `config/api_keys.json` (via `config_manager`) |
| 2 | Web & Mobile Client | `dashboard/web/src/`, `dashboard/static/app.html`, `command-center/` | Browser `sessionStorage` / `localStorage` |
| 3 | Unified API Gateway | `dashboard/server.py` (FastAPI + WS + `X-Trace-Id` + Bearer auth) | `sessions` / `paired_devices` |
| 4 | Real-Time Event Bus | `core/event_bus.py` + WS `/ws` broadcast | `ayat_os.db` (`system_events`) + ring buffer |
| 5 | AYAT Brain Orchestrator | `core/brain_orchestrator.py` + `core/gemini.py` | Metrics, cooldowns, audit ring buffer |
| 6 | Conversation & Context | `core/conversation_engine.py`, `core/prompt_context.py`, `core/prompt.txt` | `ayat_os.db` (`conversations`, `messages`) |
| 7 | LLM Provider Router | `core/brain_orchestrator.py`, `core/gemini.py`, `core/tasks/brain.py`, `providers/llm_openai.py` | Provider env vars + `config_manager` |
| 8 | Voice & Audio Engine | `core/voice_router.py`, `core/voice_pipeline.py`, `core/human_voice/*`, `providers/stt_*`, `tts_*` | Audio device prefs + Whisper cache |
| 9 | Emotion & Companion | `core/emotion_engine.py`, `core/persona.py`, `core/islamic_knowledge.py` | `config/emotions.json` |
| 10 | Avatar & VXE | `dashboard/web/src/visual/*`, `AyatCore3D.tsx`, `gui/companion_portrait.py`, `gui/support_orb.py`, `core/avatar.py` | Quality profile + runtime state |
| 11 | Memory & Knowledge | `core/memory_facade.py`, `memory/memory_manager.py`, `core/ayat_store.py`, `data/obsidian_vault/` | `long_term.json` + `ayat_os.db` + semantic index |
| 12 | Agent Runtime | `core/orin_control_plane.py`, `agents/*.md`, `core/ayat_intelligence.py` | `ayat_os.db` (`tasks`, `audit_events`, `intelligence_evals`) |
| 13 | Task & Workflow Engine | `core/tasks/engine.py`, `core/tasks/store.py`, `core/ayat_store.py` (`automations`) | `memory/tasks/*.json` + `ayat_os.db` |
| 14 | Skill Registry & Executor | `core/skill_registry.py`, `core/skill_smoke.py`, `core/capability_*.py`, `skills/*` | `skills/*.json` + `ayat_os.db` (`capability_*`) |
| 15 | MCP Runtime | `core/mcp/gateway.py` (FastMCP 4) + `core/mcp/client_manager.py` | `ayat_os.db` (`mcp_servers`) |
| 16 | Plugin & Action Runtime | `core/action_loader.py`, `core/plugin_loader.py`, `core/plugin_catalog.py`, `actions/*`, `plugins/*` | `config/api_keys.json` (`plugin_enabled`) |
| 17 | Computer-Use Engine | `actions/computer_control.py`, `window_control.py`, `browser_control.py`, `file_controller.py`, `core/desktop_browser.py`, `core/desktop_services.py` | Scoped workspace + `core/undo.py` |
| 18 | Integration Manager | `core/integrations/*`, `core/connector_ecosystem.py`, `core/api_marketplace.py`, `core/smart_home.py`, `core/music_studio.py` | `ayat_os.db` + `core/secretstore.py` |
| 19 | Research & Discovery | `core/evolve/*`, `core/capability_discovery.py`, `core/api_marketplace.py` | `ayat_os.db` (`evolve_*`) |
| 20 | Self-Engineering Engine | `core/ayat_intelligence.py`, `actions/dev_agent.py`, `core/code_checks.py` | `ayat_os.db` (`skill_drafts`) + sandbox diffs |
| 21 | Security & Permissions | `core/permission_broker.py`, `core/secretstore.py`, `core/mcp/gateway.py`, `core/orin_control_plane.py` | `ayat_os.db` (`permission_grants`, `audit_events`) |
| 22 | Observability & Audit | `core/backend_intelligence.py`, `core/desktop_services.py`, `core/event_bus.py` | `ayat_logs.db` + `ayat_os.db` |
| 23 | Storage & Backup Layer | `core/paths.py`, `core/migrations.py`, `core/ayat_store.py` | `memory/ayat_os.db`, `memory/backups/` |

---

## 3. Explicit Resolution of Architectural Tensions (Part N)

1. **Desktop/web conversation separation:** `main.py` Live session and `dashboard/server.py` `/api/chat` now share `core.prompt_context.build_shared_context()`, `core.memory_facade`, and `core.ayat_store` persistence so web, mobile, and desktop share the same memory and conversation timeline.
2. **Multiple task engines (`ORIN` vs `core/tasks/engine.py`):** `core/orin_control_plane.py` is the **single policy, approval, and presence plane**; every authorized execution dispatches to the **singleton `TaskEngine`** (`core/tasks/desktop.ensure()`) via `dispatch_to_task_engine()` and syncs lifecycle status back via `sync_task_runtime_status()`. No second task executor exists.
3. **Provider routing inconsistencies:** `BrainOrchestrator` owns the 17-provider registry, cooldowns, latency/error metrics, and `local_first` / `offline` modes; `core/gemini.py` and `core/tasks/brain.py` retain Gemini Live/tool-call signature support while reporting health/metrics into the shared orchestrator; legacy `core/llm_client.py` delegates settings via `core.paths.data_dir()` and is clearly scoped as an Ollama/OpenAI helper.
4. **Ollama integration gaps:** `BrainOrchestrator.build_provider_chain()` preserves keyless local runtimes (`api_key="local-runtime"`), honors `local_only` + `providers.llm_model` from `config_manager`, and performs live `/v1/models` or `/api/tags` discovery without filtering out local runtimes.
5. **Fragmented memory:** `core/memory_facade.py` unifies the 9 logical layers across `memory/memory_manager.py` (`long_term.json`), `core/ayat_store.py` (`ayat_os.db` conversations/messages), task memory (`memory/tasks/`), knowledge/Obsidian (`data/obsidian_vault/`), and local semantic indexing with conflict/duplicate detection and gated writes.
6. **MCP registry vs actual execution:** Seeded rows stay `REGISTERED` or `INTERNAL`; `CONNECTED` is claimed only after live `McpClientManager` (`stdio`/`streamable-http`/`sse`) `initialize` + `tools/list` handshake, and `core/mcp/gateway.py` mounts all internal & external tools under FastMCP 4 middleware.
7. **Skill discovery vs actual installation:** `core/skill_registry.py` separates manifest presence from `smoke_test_skill()` execution and `capability_lifecycle` verification; `capability_adapter.py` enforces explicit approval before dependency installs.
8. **Event and logging fragmentation:** `core/event_bus.py` standardizes the Part L schema (`event_id`, `ts`, `task_id`, `conversation_id`, `component`, `action`, `status`, `duration_ms`, `provider`, `error`, `approval_state`, `summary`) while preserving `publish(topic, source, payload)` compatibility.
9. **Duplicate action systems:** Built-in `actions/*.py` (`action_loader`), `plugins/*.py` (`plugin_loader` + `plugin_catalog`), and `skills/*.json` are all surfaced through `core/mcp/gateway.py` (`actions`, `plugins`, `core`, `ext` namespaces) with one `AyatGatewayMiddleware` RBAC + 2-step approval path.
10. **PySide6 vs PyQt6 dependency drift:** `PyQt6>=6.6,<7` (`requirements.txt`) is the single authoritative Qt runtime used by `ui.py`, `gui/`, and `AYAT.spec`. Any historical `PySide6` doc references are corrected to `PyQt6`.
11. **Legacy Jarvis/Mark branding vs AYAT identity:** Upstream `FatihMakes/Mark-LVIII` copyright and `CC BY-NC 4.0` `LICENSE` are preserved in repository attribution files, while runtime user-facing identity (`core/brand.py`, `core/edition.py`, `gui/theme.py`, `core/tasks/engine.py` `default_context()`) consistently presents **AYAT** (*"Your world, understood."*) and passes `test_branding_audit`.
12. **Incomplete tests & deployment docs:** All recovered branch tests (`pr/6`, `007b`, `activepieces`) are integrated alongside `tools/test_ayat_suite.py` and documented with exact `PASS` / `NOT RUN` / `BLOCKED` status in `docs/TEST_AND_VERIFICATION_MATRIX.md`.

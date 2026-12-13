# AYAT Screen Completion Report

**Persona:** Jarvis-class personal OS + modest Muslim girlfriend companion (AYAT).  
**Rule:** Dual-surface — web `dashboard/web` and desktop `gui/`.  
**Date:** 2026-12-09 (Asia/Calcutta)  
**Branch evidence:** current `cursor/reference-integration-map-007b`

Legend: **DONE** = usable + API/core wired · **PARTIAL** = UI exists, depth/honesty limits · **MISSING** = no surface

| # | Screen | Web | GUI | API / core | Status | Notes |
|---|---|---|---|---|---|---|
| 1 | Command Center | `CommandCenter.tsx` | `CommandCenterPage` | brain/agents/tasks/mcp/logs/memory/desktop | **DONE** | Multi-panel; humanoid portrait hero + SupportOrb support-only |
| 2 | AI Organisation Office | `OrganisationOffice.tsx` | `OrganisationOfficePage` | agents/tasks/logs + create/approve | **DONE** | Depts + coworker profile select + relationships + kanban Approve + delegate + events |
| 3 | Home / HUD avatar | `AyatCore3D` + `ModestCompanionPortrait` | `CompanionPortraitWidget` + HUD | Live session | **DONE** (mesh PARTIAL) | Portrait-first dual-surface; optional Three-VRM; licensed hijab VRM still user-supplied |
| 4 | Avatar Studio | `AvatarStudioPanel` | `AvatarStudioPage` | outfit/gesture/state | **DONE** | Dual-surface; VRM still gated |
| 5 | AI Brain | `BrainPanel` | `AIBrainPage` | `/api/brain/status` | **DONE** | |
| 6 | Voice Studio | `VoiceStudioPanel` | `VoiceStudioPage` | synthesize/transcribe/diagnostics | **DONE** | Human neural ladder |
| 7 | Memory | `MemoryExplorerPanel` | `MemoryPage` | memory façade + domain graph | **DONE** | Knowledge-graph domains/relationships (honest empty) |
| 8 | Perception | `PerceptionPanel` | `PerceptionPage` | audio/cameras | **DONE** | Dual-surface |
| 9 | Agents & Tasks | `AgentsTasksPanel` | `AgentTaskPage` | `/api/agents` `/api/tasks` + `list_recent_tasks` / Approve | **DONE** | GUI uses control plane directly (no dead get_tasks) |
| 10 | Skills | `SkillsPanel` | `SkillCenterPage` | `/api/skills` | **DONE** | |
| 11 | Plugins | `PluginsPanel` | `PluginsPage` | `/api/plugins` | **DONE** | companion_checkin + jarvis_status |
| 12 | MCP & Auto | `McpAutomationsPanel` | `MCPCenterPage` | mcp connect + automations create/run | **DONE** | Web Connect button + GUI CONNECT/RUN; honest CONNECTED |
| 13 | Discover | `DiscoverPanel` | `DiscoverPage` | `/api/discover` | **DONE** | Structured results + source health |
| 14 | Evolve | `EvolvePanel` | `EvolvePage` | evolve store | **DONE** | Dual-surface; no auto-install |
| 15 | Capabilities | `CapabilityCenter` | `CapabilitiesPage` | capability_adapter | **DONE** | Dual-surface |
| 16 | Terminal | floating win | `TerminalPage` | `/api/terminal/run` + approved | **DONE** | Dual-surface; OS-aware shell; approval path |
| 17 | Browser | `BrowserPanel` | `BrowserPage` + `WebOSPage` TRY EMBED | desktop status + `try_create_qt_webview` | **PARTIAL** | Embed + Web OS host URL wiring done; Windows WebView2 runtime still required |
| 18 | Files | `FileManagerPanel` | `FilesPage` | files API / workspace browse | **DONE** | Dual-surface read/preview |
| 19 | Desktop Manager | `DesktopManagerPanel` | `DesktopManagerPage` | desktop status + obs system | **DONE** | Web host honesty; native app list Windows-only on GUI |
| 19b | Web OS Host | Desktop Host panel + `/os/` | `WebOSPage` | dashboard URL via `set_web_os_url` | **DONE** (embed PARTIAL) | EXE-2 complete; in-Qt `/os/` embed needs Windows |
| 20 | Logs | floating | `LogsPage` | `/api/logs` + list_events | **DONE** | Dual-surface |
| 21 | Live Monitor | floating (host gauges + obs) | `SystemMonitorPage` | observability + metrics | **DONE** | Web host tiles + GUI process/display/audio |
| 22 | News | floating | `NewsPage` | fetch_news | **DONE** | Dual-surface |
| 23 | Devices | floating | `DevicesPage` | list/register devices | **DONE** | Register status is **PAIRED** (not fake CONNECTED) |
| 24 | Music | `MusicStudio` | `MusicPage` | music studio | **DONE** | Dual-surface |
| 25 | Smart Home | `SmartHomeCenter` | `SmartHomePage` | smart_home | **DONE** | Dual-surface |
| 26 | API Market | `ApiMarketplace` | `ApiMarketPage` | api_marketplace | **DONE** | Dual-surface |
| 27 | Alerts | notifications win | `AlertsPage` | ayat_store notifications | **DONE** | Dual-surface |
| 28 | Settings / Security | `SecurityBackupPanel` | Settings/Security | backup/auth | **DONE** | Bearer paste + backup |
| 29 | Self-heal | — | `SelfHealingPage` | heal + voice/browser/plugin probes | **DONE** | Desktop diagnostics; honest UNAVAILABLE |
| 30 | Islamic knowledge | `IslamicKnowledgePanel` | `IslamicKnowledgePage` | `/api/islamic` + islamic_knowledge | **DONE** | Dual-surface verified entries + qibla/hijri/salah |
| 31 | Research & Reports | `ResearchReportsPanel` | `ResearchPage` | `/api/research` | **DONE** | Honest empty when `reports/` has no `.md` |

## Auth honesty

| Check | Evidence |
|---|---|
| No fake CONNECTED without Bearer | Header: `API ONLINE · AUTHED` only when `health && token`; else `AUTH REQUIRED` |
| Local preview session | `POST /api/dev/session` — loopback + `AYAT_DEV_AUTH=1` only |
| Office / Agents gate | `OrganisationOffice` + `AgentsTasksPanel` show auth banners instead of raw 401 noise |

## Girlfriend + Jarvis acceptance (persona)

| Check | Evidence |
|---|---|
| Modest Muslim girlfriend tone | `core/prompt.txt` [RELATIONSHIP]; `agents/companion.md`; personality `girlfriend` |
| Jarvis act-with-tools | prompt + plugins `jarvis_status`, `companion_checkin` |
| Human speak | Edge/OpenAI ladder in `voice_pipeline` |
| Dual-surface Office/Plugins/Terminal/Files/Discover/Capabilities/Market/Alerts | web + `gui/ops_pages.py` |

## Remaining highest leverage (honest blockers)

1. Interactive desktop EXE-5 QA (optional residual) — CI soft-smoke green (`docs/AYAT_EXE_SMOKE_EVIDENCE.md`); deeper click-through still recommended on a user PC
2. Licensed **persona-fitting** VRM companion mesh — place redistributable `ayat.vrm` under `dashboard/static/os/avatars/`; portrait-first humanoid already ships dual-surface without it  
3. Hardware-mic Playwright capture smoke (browser permission + device) — mic-free listen→act→speak smoke is green (`tools/test_listen_command_speak_smoke.py`)  


# AYAT Screen Completion Report

**Persona:** Jarvis-class personal OS + modest Muslim girlfriend companion (AYAT).  
**Rule:** Dual-surface — web `dashboard/web` and desktop `gui/`.  
**Date:** 2026-12-09 (Asia/Calcutta)  
**Branch evidence:** current `cursor/reference-integration-map-007b`

Legend: **DONE** = usable + API/core wired · **PARTIAL** = UI exists, depth/honesty limits · **MISSING** = no surface

| # | Screen | Web | GUI | API / core | Status | Notes |
|---|---|---|---|---|---|---|
| 1 | Command Center | `CommandCenter.tsx` | `CommandCenterPage` | brain/agents/tasks/mcp/logs/memory/desktop | **DONE** | Multi-panel; companion cell only |
| 2 | AI Organisation Office | `OrganisationOffice.tsx` | `OrganisationOfficePage` | agents/tasks/create/approve | **DONE** | Depts + kanban + delegate |
| 3 | Home / HUD avatar | `AyatCore3D` | HUD home | Live session | **PARTIAL** | Procedural web; mesh desktop |
| 4 | Avatar Studio | window/settings | `AvatarStudioPage` | outfit/gesture | **PARTIAL** | |
| 5 | AI Brain | `BrainPanel` | `AIBrainPage` | `/api/brain/status` | **DONE** | |
| 6 | Voice Studio | `VoiceStudioPanel` | `VoiceStudioPage` | synthesize/transcribe/diagnostics | **DONE** | Human neural ladder |
| 7 | Memory | `MemoryExplorerPanel` | `MemoryPage` | memory façade | **DONE** | |
| 8 | Perception | `PerceptionPanel` | `PerceptionPage` | audio/cameras | **DONE** | Dual-surface |
| 9 | Agents & Tasks | `AgentsTasksPanel` | `AgentTaskPage` | `/api/agents` `/api/tasks` | **DONE** | |
| 10 | Skills | `SkillsPanel` | `SkillCenterPage` | `/api/skills` | **DONE** | |
| 11 | Plugins | `PluginsPanel` | `PluginsPage` | `/api/plugins` | **DONE** | companion_checkin + jarvis_status |
| 12 | MCP & Auto | `McpAutomationsPanel` | `MCPCenterPage` | mcp + automations | **DONE** | Honest CONNECTED |
| 13 | Discover | `DiscoverPanel` | research field | `/api/discover` | **PARTIAL** | |
| 14 | Evolve | `EvolvePanel` | `EvolvePage` | evolve store | **DONE** | Dual-surface; no auto-install |
| 15 | Capabilities | `CapabilityCenter` win | — | lifecycle API | **PARTIAL** | |
| 16 | Terminal | floating win | — | `/api/terminal/run` | **PARTIAL** | GUI via tools elsewhere |
| 17 | Browser | `BrowserPanel` | `BrowserPage` | desktop status | **PARTIAL** | WebView2 embed pending Win |
| 18 | Files | `FileManagerPanel` | — | files API | **PARTIAL** | |
| 19 | Desktop Manager | — | `DesktopManagerPage` | desktop services | **PARTIAL** | |
| 20 | Logs | floating | `LogsPage` | `/api/logs` + list_events | **DONE** | Dual-surface |
| 21 | Live Monitor | floating | `SystemMonitorPage` | backend intel | **PARTIAL** | |
| 22 | News | floating | `NewsPage` | fetch_news | **DONE** | Dual-surface |
| 23 | Devices | floating | `DevicesPage` | list/register devices | **DONE** | Dual-surface |
| 24 | Music | `MusicStudio` | `MusicPage` | music studio | **DONE** | Dual-surface |
| 25 | Smart Home | `SmartHomeCenter` | `SmartHomePage` | smart_home | **DONE** | Dual-surface |
| 26 | API Market | `ApiMarketplace` | — | marketplace | **PARTIAL** | |
| 27 | Alerts | notifications win | — | notifications | **PARTIAL** | |
| 28 | Settings / Security | `SecurityBackupPanel` | Settings/Security | backup/auth | **DONE** | |
| 29 | Self-heal | — | `SelfHealingPage` | heal | **PARTIAL** | |
| 30 | Islamic knowledge | chat/tools | `IslamicKnowledgePage` | islamic_knowledge | **DONE** | |

## Girlfriend + Jarvis acceptance (persona)

| Check | Evidence |
|---|---|
| Modest Muslim girlfriend tone | `core/prompt.txt` [RELATIONSHIP]/ `agents/companion.md`; personality `girlfriend` |
| Jarvis act-with-tools | prompt + plugins `jarvis_status`, `companion_checkin` |
| Human speak | Edge/OpenAI ladder in `voice_pipeline` |
| Dual-surface Office/Plugins | web + `gui/pages.py` |

## Remaining highest leverage

1. GUI mirrors for News/Logs/Devices/Music/SmartHome/Perception/Evolve  
2. Windows `qtwebview2` embed (EXE-3)  
3. Licensed VRM companion mesh (keep orb support-only)  
4. Playwright listen→speak smoke on a machine with mic  

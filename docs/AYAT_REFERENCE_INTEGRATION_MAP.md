# AYAT — Repository → Feature Integration Map

**Status:** living document under `/goal` full dashboard rebuild  
**Rule:** every mandatory reference accounted for; integrate compatible pieces or justify exclusion with licence/architecture evidence.

## Recovered conversation links

See `docs/project-intelligence/recovered_repo_links.md` (98 unique GitHub URLs from transcript).

## Mandatory research rows

| Repo | URL | Licence | Features worth adapting | AYAT destination | Integration |
|---|---|---|---|---|---|
| CrewSpace | https://github.com/priyansh19/CrewSpace | TBD | Org/coworker dashboard patterns | `OrganisationOffice.tsx`, agents API | PENDING research agent |
| Atlas | https://github.com/DCode-v05/Atlas | TBD | Mission/agent ops UI | Command Center + Office | PENDING |
| mission-control-v2 | https://github.com/diosastudio/mission-control-v2 | TBD | Control-plane panels | Command Center | PENDING |
| mission-control-dashboard | https://github.com/crates/mission-control-dashboard | TBD | Status dashboard cards | Command Center | PENDING |
| agency | https://github.com/christag/agency | TBD | Agency/dept model | OrganisationOffice DEPTS | PENDING |
| agent-status-dashboard | https://github.com/andybaran/agent-status-dashboard | TBD | Agent status tiles | Command Center agents cell | PENDING |
| ARPAHLS/avatar | https://github.com/ARPAHLS/avatar | TBD | Avatar/expression patterns | `AyatCore3D`, gui avatar | PENDING |
| VoiceOrbs | https://github.com/amunozdev/voiceorbs | MIT | 7-state audio-reactive orbs (support visual) | Companion strip / Voice Studio support orb | PENDING (not full-bleed) |
| voice-orb-visualizer | https://github.com/OrbitingBucket/voice-orb-visualizer | TBD | Organic blob (support) | optional Voice Lab | PENDING |
| Voice_Blobs / Blob 2 | *(exact URL not in transcript)* | — | — | — | SEARCHING — do not invent |
| Milady avatars | https://github.com/milady-ai/avatars | check per asset | VRM packs / animations | companion pipeline | PENDING licence |
| Milady app | https://github.com/milady-ai/milady | MIT | Companion desktop patterns | study only | PENDING |
| Lochara | https://github.com/ANonABento/lochara | MIT | Robot-maid / VRM pipeline | avatar asset pipeline | PENDING |
| Obefree CC0 / Ekza | not in transcript as GH URL | — | humanoid refs | avatar | SEARCHING |
| agno | https://github.com/agno-agi/agno | TBD | agent framework ideas | ORIN / TaskEngine (study) | PENDING — adapt not replace |
| langgraph | https://github.com/langchain-ai/langgraph | TBD | graph workflows | optional Phase G | EVALUATE |
| hermes-agent | https://github.com/NousResearch/hermes-agent | TBD | agent patterns | `docs/AYAT_HERMES_ADAPTATION_BLUEPRINT.md` | STUDY |
| crewAI | https://github.com/crewAIInc/crewAI | TBD | crew/dept roles | OrganisationOffice | STUDY |
| tauri / wry | https://github.com/tauri-apps/tauri · wry | Apache/MIT | webview host ideas | EXE plan — PyQt+WebView2 preferred | STUDY / REJECT Electron-like replace |
| WebView2Samples / Browser | MicrosoftEdge/* | MIT | embedded browser | `gui` BrowserPage / EXE-3 | PENDING |
| pywebview | https://github.com/r0x0r/pywebview | BSD | fallback window | `core/desktop_browser.py` | PROBED |
| CEF / servo | chromiumembedded/cef · servo/servo | BSD | heavy browsers | REJECT default (EXE plan) | JUSTIFY |
| playwright | https://github.com/microsoft/playwright | Apache-2.0 | automation only | automation; not UI browser | KEEP |

## Implementation progress (dashboard)

| Screen | Status |
|---|---|
| Command Center (multi-panel, live APIs) | IN PROGRESS — `CommandCenter.tsx` |
| AI Organisation Office | IN PROGRESS — `OrganisationOffice.tsx` |
| Nav categories + Apps group | IN PROGRESS |
| Companion no longer full-bleed | IN PROGRESS |
| Remaining operational screens polish | PENDING |
| Dual-surface gui mirrors | PENDING |
| Voice listen/speak E2E | PENDING |

## Honesty

Particle/orb visuals remain **supporting** only inside a bounded companion cell. Fake telemetry is forbidden; empty states must say why (auth / API).

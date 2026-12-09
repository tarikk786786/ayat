# AYAT Repository Integration Completion Report

Companion identity: **Jarvis-class automation** wrapped in **AYAT** — Tarik’s modest Indian Muslim AI girlfriend-companion.  
Canonical research table: `docs/AYAT_REFERENCE_INTEGRATION_MAP.md`  
Product plan: `docs/AYAT_JARVIS_PERSONAL_OS_PLAN.md`

## Integrated (code in tree)

| Upstream / capability | AYAT destination | Evidence |
|---|---|---|
| Mission Control / agent-status patterns | Command Center + Office presence | `CommandCenter.tsx`, `OrganisationOffice.tsx`, `orin_control_plane.agent_presence_board` |
| VoiceOrbs 7-state orb (patterns) | SupportOrb web + gui (support-only) | `visual/SupportOrb.tsx`, `gui/support_orb.py` |
| Humanoid companion portrait | Web SVG + desktop QPainter | `ModestCompanionPortrait.tsx`, `gui/companion_portrait.py` |
| Three-VRM optional mesh | Web OS when `ayat.vrm` present | `VrmCompanion.tsx` + `@pixiv/three-vrm` |
| edge-tts neural speak | `providers/tts_edge.py` → voice_pipeline | `tools/test_human_neural_voice.py` |
| OpenAI TTS/Whisper | `providers/tts_openai.py` | key-gated; honest unconfigured |
| faster-whisper STT | voice_pipeline transcribe | requirements + API |
| Browser Web Speech | ConversationPanel live mic | web build |
| Playwright (automation only) | `core/desktop_browser.py` | desktop status API |
| Drop-in plugins (Jarvis tools) | `core/plugin_catalog` + `/api/plugins` | `companion_checkin`, `jarvis_status` |
| Localhost preview auth (honest) | `POST /api/dev/session` + badge AUTHED/AUTH REQUIRED | `AYAT_DEV_AUTH=1` loopback only |
| Authorised terminal dual-surface | Web float + `TerminalPage` | `approved` body flag + APPROVAL_REQUIRED |
| Workspace files dual-surface | `FileManagerPanel` + `FilesPage` | browse/preview under BASE_DIR |

## Justified exclusion / study-only

| Repo | Decision | Why |
|---|---|---|
| agency (AGPL) | STUDY | Licence too heavy to vendor |
| Atlas (no licence) | STUDY UX only | No SPDX |
| Voice_Blobs | STUDY | No licence |
| milady avatars | REJECT vendor | No licence + wrong persona |
| CEF / Servo / Tauri-as-shell | REJECT | AYAT stays PyQt6 + WebView2 |
| Obefree CC0 humanoid | NOT FOUND | No CC0 humanoid artifact |
| bodhan indic-speak | EXCLUDED | Companion-prohibitive licence |

## Pending (honest)

| Item | Blocker |
|---|---|
| `xiaosuawa/QtWebView` embed | Helper + BrowserPage TRY EMBED wired; needs Windows/`qtwebview2` runtime verification |
| Full VRM girlfriend mesh | User must supply redistributable modest hijab VRM at `static/os/avatars/ayat.vrm` |
| Silero as primary VAD | Flagged; not yet primary path |
| Windows EXE one-file smoke | `packaging/ayat.spec` scaffolded; needs Win10/11 + WebView2 host |

## Tests run this arc

- `tools/test_human_neural_voice.py` — Edge SwaraNeural MP3  
- `tools/test_voice_pipeline.py` — language routing  
- `tools/test_voice_e2e_separate_systems.py` — STT / route / TTS separate + connected  
- `tools/test_listen_command_speak_smoke.py` — listen(text)→NLU→plugin action→TTS→lip-sync ladder  
- `tools/test_screen_matrix.py` — nav/API/auth/terminal dual-surface smoke  
- `tools/test_plugin_catalog.py` — plugin discovery  
- `tools/test_desktop_browser_embed.py` — qtwebview2 honesty on non-Windows  

## Goal audit snapshot (requirement ↔ evidence)

| # | Requirement | Evidence | Status |
|---|---|---|---|
| 1 | Reference map for mandatory repos | `docs/AYAT_REFERENCE_INTEGRATION_MAP.md` + verification log | **DONE** (exclusions justified) |
| 2 | Command Center multi-panel, backend-connected | `CommandCenter.tsx` + `CommandCenterPage` + live APIs | **DONE** |
| 3 | AI Organisation Office (depts/profiles/relationships/tasks/events) | `OrganisationOffice.tsx` + `OrganisationOfficePage` | **DONE** |
| 4 | Humanoid companion; orb support-only | `ModestCompanionPortrait` / `companion_portrait.py` / optional VRM | **DONE** (licensed VRM asset optional) |
| 5 | Operational screens dual-surface | Screen report rows 5–30; matrix tests | **DONE** (Browser PARTIAL on Linux) |
| 6 | Voice E2E separate STT/NLU/TTS/lip-sync | listen/speak/neural/e2e tests | **DONE** (hardware mic not required for smoke) |
| 7 | Windows EXE / WebView2 | EXE-2 Web OS URL wiring done; `ayat.spec` + `build_windows.ps1`; TRY EMBED | **BLOCKED** — EXE-3/4/5 need Windows host |
| 8 | Reports + tests | screen + integration reports; suite green on agent | **DONE** with honest EXE blocker |

## Verdict

Research map is filled. Voice + Command/Office + Plugins + Terminal/Files dual-surface form a **Jarvis cockpit with AYAT girlfriend heart**. Goal remains **active** until Windows EXE WebView embed is verified on a Windows host (and optional redistributable VRM is supplied).

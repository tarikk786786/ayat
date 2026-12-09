# AYAT — Reference Integration Map

**Generated / re-verified:** 2026-12-09 (GitHub REST `GET /repos/{owner}/{repo}` + raw README/LICENSE fetches; sparse trees only — no full history clones)  
**Purpose:** Authoritative evidence table for dashboard / avatar / agent-framework / desktop-webview reference repos considered for AYAT (**Command Center**, **AI Organisation Office**, companion visual, desktop EXE).  
**Rules:** Status is evidence-based. Licences come from GitHub `license.spdx_id` and/or raw LICENSE text — **never invented**. `Integration` stays **PENDING** until code is adapted under AYAT licence/architecture constraints unless a narrower decision is recorded.

**AYAT destinations (current tree):**

| Surface | Path |
|---|---|
| Command Center | `dashboard/web/src/components/CommandCenter.tsx` |
| AI Organisation Office | `dashboard/web/src/components/OrganisationOffice.tsx` |
| Agents & Tasks panel | `dashboard/web/src/components/OsWorkspaces.tsx` (`AgentsTasksPanel`) |
| Companion / voice visual | `ModestCompanionPortrait.tsx` (hero) + optional `VrmCompanion.tsx`; SupportOrb/`ParticleOrb` support-only; desktop `gui/companion_portrait.py` + `gui/support_orb.py` |
| App shell / nav | `dashboard/web/src/App.tsx` (`core` → Command Center, `office` → AI Office) |
| Backend orchestration | `core/tasks/`, `core/event_bus.py`, `core/brain_orchestrator.py`, `core/capability_*.py`, `core/gemini.py` |
| Desktop browser / EXE | `gui/` + `core/desktop_browser.py` + `core/paths.py` · plan `docs/AYAT_DESKTOP_EXE_PLAN.md` |

**Column key:** Status = `VERIFIED` (public API 200) \| `404` \| `PRIVATE`. Test evidence = none unless a command was run in this pass.

---

## 1. Dashboard / organisation (prior + mandatory leftovers)

| Repo | URL | Status | Licence | Stack summary | Reuse targets in AYAT | Integration decision | Test evidence |
|---|---|---|---|---|---|---|---|
| **CrewSpace** | https://github.com/priyansh19/CrewSpace | **VERIFIED** (public, API 200, `main`) | **MIT** (`LICENSE` present; API SPDX MIT) | React 18 + Vite + Tailwind + R3F/Drei; Express 5 + TS; PostgreSQL + Drizzle; SSE; better-auth; pnpm monorepo (`server/`, `desktop-electron/`, `packages/*`) | `OrganisationOffice.tsx` (office layout, dept desks, status); `CommandCenter.tsx` (activity / budget / heartbeat); `OsWorkspaces.tsx` task board; `core/tasks/` + memory for heartbeat/budget | **ADAPT patterns** (MIT) — org/kanban/dept desks **in tree** (not full 3D office vendor) | `tools/test_screen_matrix.py` |
| **Atlas** | https://github.com/DCode-v05/Atlas | **VERIFIED** (public, API 200, `main`) | **None declared** (API `license: null`; raw `LICENSE` → 404). Treat as unclear / ARR until clarified | Python 3.11+ FastAPI + Pydantic v2 + SSE; React 18 + Vite + TS + Tailwind + Zustand + `react-force-graph-2d`; optional Postgres; Bedrock/Mistral | `OrganisationOffice.tsx` (dept hierarchy concepts); `CommandCenter.tsx` (comms graph / metrics / HITL UX); `core/event_bus.py` + `core/tasks/` (event schema discipline) | **STUDY** UX/event contracts only until licence clarified — **do not vendor** | none yet |
| **mission-control-v2** | https://github.com/diosastudio/mission-control-v2 | **VERIFIED** (public fork of `smolboon/mission-control`, API 200, `main`) | **MIT** (raw `LICENSE`: Builderz Labs MIT; API SPDX MIT) | Next.js 16 + TypeScript + SQLite; WebSocket + SSE; ~32 panels; pnpm. Same product family as crates fork / builderz branding | `CommandCenter.tsx` (multi-panel shell, stats, cost, connection HUD); `OrganisationOffice.tsx` (office sprites / squad layout); optional `core/` status APIs | **ADAPT patterns** — pick **one** mission-control lineage revision; **PENDING code** | none yet |
| **mission-control-dashboard** | https://github.com/crates/mission-control-dashboard | **VERIFIED** (public fork of `smolboon/mission-control`, API 200, `main`; homepage `https://mc.builderz.dev`) | **MIT** (raw `LICENSE`: Builderz Labs MIT; API SPDX MIT) | Same mission-control family (Next.js / TS / SQLite). Prefer **diff vs sibling fork**, do not integrate twice | Same destinations as mission-control-v2 | **ADAPT patterns** after consolidating with v2 / upstream — **PENDING code** | none yet |
| **agency** | https://github.com/christag/agency | **VERIFIED** (public, API 200, `master`) | **AGPL-3.0** (API + raw `LICENSE`) | Python 3.11+ / FastAPI / Jinja2 + Tailwind CDN; **no DB** (markdown + YAML); CLI `agency`; Claude Code / Codex / Gemini / Aider / Goose / OpenCode / Pi integrations | `OrganisationOffice.tsx` (profiles, pipeline stages); `CommandCenter.tsx` (fleet health / attention queue); `core/tasks/` Observe→Propose→Decide→Execute concept | **STUDY** pipeline & multi-tool org UX; **REJECT casual code copy** (AGPL) without legal sign-off — **PENDING** | none yet (upstream README claims 98 tests; not run here) |
| **agent-status-dashboard** | https://github.com/andybaran/agent-status-dashboard | **VERIFIED** (public, API 200, `main`) | **MIT** | Pure Python/Flask + vanilla JS; SQLite; Docker/GHCR; tiny tree | `CommandCenter.tsx` (status tiles, staleness, activity); `OrganisationOffice.tsx` (working time / current task); thin status ingest via `core/event_bus.py` / `core/tasks/` | **ADAPT patterns** (MIT) — agent tiles/staleness **in tree** | live `/api/agents` + screen matrix |

### Notes — mission-control forks

- `diosastudio/mission-control-v2` and `crates/mission-control-dashboard` both report `parent`/`source` **`smolboon/mission-control`**.
- README/homepage branding also points at builderz (`mc.builderz.dev`). Research **one** lineage deeply.

### Notes — Atlas licence honesty

GitHub reports **no SPDX licence** and raw `LICENSE` is **404**. Useful for Command Center / org UX study only until the owner clarifies terms.

---

## 2. Avatar / companion / character

| Repo | URL | Status | Licence | Stack summary | Reuse targets in AYAT | Integration decision | Test evidence |
|---|---|---|---|---|---|---|---|
| **ARPAHLS/avatar** | https://github.com/ARPAHLS/avatar | **VERIFIED** (public, API 200, `main`; homepage arpacorp.net) | **MIT** (API + raw `LICENSE`) | JS/Electron desktop overlay + browser; Three.js / VRM / VRMA; lip-sync to AI / local LLM / arbitrary audio; VRoid Hub | Companion mesh / lip-sync patterns for future 3D avatar surface; study vs current `visual/ParticleOrb` / `SupportOrb` orb path; desktop overlay ideas for `gui/` | **ADAPT patterns** (MIT) for VRM lip-sync / overlay — **PENDING code**; do not force Electron shell (AYAT stays PyQt6) | none yet |
| **ANonABento/lochara** | https://github.com/ANonABento/lochara | **VERIFIED** (public, API 200, `main`) | **MIT** (API + raw `LICENSE` / `pyproject`) | Python 3.11+ CLI + agent skills; local VRoid/VRM bases; FLUX / AssetFurnace / Blender recipe builds → GLB; Apple Silicon / NVIDIA | Offline character pipeline research for modest companion mesh assets; export targets for web/VTubing | **STUDY** local character pipeline; optional later asset pipeline — **PENDING code**. Heavy local ML — not a default install | none yet |
| **milady-ai/avatars** | https://github.com/milady-ai/avatars | **VERIFIED** (public, API 200, `main`) | **None declared** (API `license: null`; raw `LICENSE` → 404) | Asset pack: `vrms/` (community + official VRMs), `animations/` (idle/emotes/mixamo FBX/GLB), previews/backgrounds for milady | Reference only for VRM pack layout / animation naming — **not** AYAT persona art | **REJECT vendor** (no licence + wrong brand/persona) — **STUDY** folder layout only | none yet |
| **milady-ai/milady** | https://github.com/milady-ai/milady | **VERIFIED** (public, API 200, `develop`) | **MIT** (API + raw `LICENSE`) | TypeScript; ElizaOS plugin stack (orchestrator, skills, Discord/Telegram/WhatsApp, TTS, SQL, etc.); “terminally online” agent product | Multi-channel gateway / plugin surface ideas vs AYAT `plugins/` + messaging; **not** persona or UI shell | **STUDY** agent/plugin packaging patterns; **REJECT** product persona/brand merge — **PENDING** selective pattern notes | none yet |

---

## 3. Voice visualisation

| Repo / query | URL / result | Status | Licence | Stack summary | Reuse targets in AYAT | Integration decision | Test evidence |
|---|---|---|---|---|---|---|---|
| **voiceorbs** | https://github.com/amunozdev/voiceorbs | **VERIFIED** (public, API 200; demo https://voiceorbs.vercel.app) | **MIT** | TypeScript / Next.js gallery; 20 copy-paste React orbs (CSS, canvas, WebGL/R3F); shared **7-state** contract; Vitest; provider adapters | `visual/tokens.ts`, `ParticleOrb.tsx`, `SupportOrb.tsx`, `visual/store.ts`; Voice Studio in `OsWorkspaces.tsx`; desktop `gui/support_orb.py` | **ADAPT patterns** — 7-state SupportOrb **support-only** (not full gallery) | web build + `gui/support_orb.py` |

### 3b. Listen / speak engines (human neural)

| Repo / API | URL | Status | Licence / access | What we take | AYAT destination | Decision | Evidence |
|---|---|---|---|---|---|---|---|
| **rany2/edge-tts** | https://github.com/rany2/edge-tts | **VERIFIED** | PyPI `edge-tts`; free Edge neural voices (no API key) | Indian female neural: `hi-IN-SwaraNeural`, `en-IN-NeerjaNeural`, `ur-IN-GulNeural` | `providers/tts_edge.py` → `core/voice_pipeline.synthesize_speech` (before robotic SAPI) | **INTEGRATED** | `tools/test_human_neural_voice.py` (SwaraNeural MP3) |
| **OpenAI TTS + Whisper** | https://platform.openai.com/docs/guides/text-to-speech | **VERIFIED** API shape | Paid API key | `gpt-4o-mini-tts` / `tts-1-hd` voices `nova`/`shimmer`; Whisper-1 STT | `providers/tts_openai.py` speak + listen fallback | **INTEGRATED** (key-gated; honest when missing) | unconfigured path unit-tested |
| **faster-whisper** | https://github.com/SYSTRAN/faster-whisper | already in reqs | **MIT** | Local multilingual STT | `core/voice_pipeline.transcribe_audio` | **INTEGRATED** when installed | existing dashboard transcription tests |
| **Browser Web Speech** | Chromium / WebView2 | platform | Google/system STT in Chrome/Edge | Live `hi-IN` recognition | `ConversationPanel.tsx` primary listen; MediaRecorder→server backup | **INTEGRATED** | web build |
| **Windows SAPI** | OS | Windows only | OS | Female WAV only | last-resort fallback | **KEEP** but demoted (robotic) | — |
| **Azure / Sarvam / VEXYL** | existing providers | prior | key / local server | Indic companion voices | unchanged ladder order above Edge | **KEEP** | dict `audio_bytes` bug fixed in pipeline |
| **voice-orb-visualizer** | https://github.com/OrbitingBucket/voice-orb-visualizer | **VERIFIED** (public, API 200, `main`) | **MIT** (API + raw `LICENSE`; npm `voice-orb-visualizer`) | TypeScript canvas library; mic + assistant audio; organic blob deformation; Rollup build; Vitest; CDN/IIFE | Alternate canvas orb physics for companion cell; compare with SupportOrb / ParticleOrb | **ADAPT patterns** (MIT, small library) — **PENDING code** | none yet |
| **Voice_Blobs** (exact name search) | https://github.com/ShejalPandey/Voice_Blobs | **FOUND / VERIFIED** (public, API 200) — exact repo-name hit for **Voice_Blobs** | **None declared** (API `license: null`; raw `LICENSE` → 404) | React + Vite + Three.js / Web Audio; experiments `blob1/`, **`blob2/`**, `blob3/`; commits `node_modules` (~29k paths) — do not clone recursively | Study particle displacement / glow for `visual/ParticleOrb.tsx` from `blob2/src/App.jsx` only | **STUDY** patterns only until licence clarified — **REJECT vendoring** | none yet |
| Search **`blob-2`** as standalone repo | — | **NOT FOUND** as dedicated voice-viz repo | — | Name collisions are unrelated (blob storage samples, etc.) | Use `Voice_Blobs` → directory `blob2/` | **N/A** | search only |

---

## 4. Agent frameworks / orchestration

| Repo | URL | Status | Licence | Stack summary | Reuse targets in AYAT | Integration decision | Test evidence |
|---|---|---|---|---|---|---|---|
| **agno-agi/agno** | https://github.com/agno-agi/agno | **VERIFIED** (public, API 200, `main`; docs.agno.com) | **Apache-2.0** | Python “self-managing agent platform”; AgentOS services, teams/workflows, REST + MCP, Company OS routines | Patterns for durable agent services, HITL, scheduling vs `core/tasks/` + capability registry | **STUDY** platform patterns; **REJECT** wholesale AgentOS adoption (AYAT already has orchestration) — selective ideas **PENDING** | none yet |
| **langchain-ai/langgraph** | https://github.com/langchain-ai/langgraph | **VERIFIED** (public, API 200, `main`) | **MIT** | Python graph/agent runtime (LangChain ecosystem); durable execution / multi-agent graphs | Graph / checkpoint mental model for `core/brain_orchestrator.py` / task engine — not a forced dependency | **STUDY**; optional later dependency only if AYAT graph needs justify it — **PENDING** | none yet |
| **NousResearch/hermes-agent** | https://github.com/NousResearch/hermes-agent | **VERIFIED** (public, API 200, `main`) | **MIT** (API + raw `LICENSE` / `pyproject`) | Python self-improving agent; TUI + gateway (Telegram/Discord/Slack/WhatsApp/Signal); skills learning loop; cron; subagents; multi-backend terminals | Skills/memory/cron/gateway patterns — see `docs/AYAT_HERMES_ADAPTATION_BLUEPRINT.md` | **ADAPT patterns** selectively per Hermes blueprint; **REJECT** replacing AYAT shell — **PENDING code** | none yet |
| **crewAIInc/crewAI** | https://github.com/crewAIInc/crewAI | **VERIFIED** (public, API 200, `main`; crewai.com) | **MIT** | Python multi-agent “crew” orchestration; role-playing autonomous agents | Org/crew role metaphors for AI Office; process patterns vs `core/tasks/` | **STUDY** crew/role patterns; avoid dual orchestration stacks unless explicitly chosen — **PENDING** | none yet |

---

## 5. Desktop / webview / embedding stack

Aligned with `docs/AYAT_DESKTOP_EXE_PLAN.md`: **PyQt6 + WebView2**, not Electron/CEF as the product shell.

| Repo | URL | Status | Licence | Stack summary | Reuse targets in AYAT | Integration decision | Test evidence |
|---|---|---|---|---|---|---|---|
| **tauri-apps/tauri** | https://github.com/tauri-apps/tauri | **VERIFIED** (public, API 200, `dev`) | GitHub API SPDX **Apache-2.0**; `LICENSE.spdx` declares **Apache-2.0 OR MIT** (`LICENSE-APACHE-2.0`, `LICENSE-MIT` in tree) | Rust desktop/mobile app framework with web frontend; security-focused bundling | Comparative study only — AYAT shell is PyQt6, not Tauri | **REJECT** as AYAT app shell (architecture); **STUDY** webview security/bundling ideas | none yet |
| **tauri-apps/wry** | https://github.com/tauri-apps/wry | **VERIFIED** (public, API 200, `dev`) | API SPDX **Apache-2.0**; `LICENSE.spdx` **Apache-2.0 OR MIT** | Rust cross-platform WebView library used by Tauri; WKWebView / WebView2 / webkitgtk backends | Underpins `xiaosuawa/QtWebView` (wryview); relevant to EXE-3 embed research | **STUDY** / indirect via qtwebview2 — **PENDING** Windows embed | none yet |
| **MicrosoftEdge/WebView2Samples** | https://github.com/MicrosoftEdge/WebView2Samples | **VERIFIED** (public, API 200, `main`) | **None declared** (API `license: null`; no root `LICENSE` file in contents listing) | Official Edge WebView2 sample apps / Getting Started / deployment samples (C++/various VS projects) | Patterns for Win32/WebView2 hosting, runtime deployment notes for EXE-3/4 | **STUDY** samples (licence unclear at API — do not assume MIT); follow Microsoft sample terms when copying | none yet |
| **MicrosoftEdge/WebView2Browser** | https://github.com/MicrosoftEdge/WebView2Browser | **VERIFIED** (public, API 200, `main`) | API SPDX **NOASSERTION** (`Other`); raw `LICENSE` is Microsoft sample **BSD-style redistribution** text (not inventing a different SPDX) | Win32 + JS sample browser built on WebView2 (VS 2019); tabs / composition demos | Built-in Browser page UX / composition reference for `gui/` Browser page | **STUDY** WebView2 browser workflows — **PENDING** Windows | none yet |
| **r0x0r/pywebview** | https://github.com/r0x0r/pywebview | **VERIFIED** (public, API 200, `master`) | **BSD-3-Clause** | Python GUI via HTML/JS; backends Cocoa/GTK/Qt/CEF/WebView2 | Fallback separate window host per EXE plan — **not** primary in-Qt embed | **ADAPT** only as **fallback** window; prefer qtwebview2 in-Qt — **PENDING** | none yet |
| **chromiumembedded/cef** | https://github.com/chromiumembedded/cef | **VERIFIED** (public, API 200, `master`) | API SPDX **NOASSERTION**; raw `LICENSE.txt` is BSD-style CEF/Google redistribution notice | C++ Chromium Embedded Framework | None as product shell (EXE plan: **not CEF**) | **REJECT** for AYAT desktop shell (+why: plan chooses system WebView2; CEF ships Chromium) — may **STUDY** if QCefView ever reconsidered | none yet |
| **servo/servo** | https://github.com/servo/servo | **VERIFIED** (public, API 200, `main`; servo.org) | **MPL-2.0** | Rust embeddable web engine / browser project | None near-term for AYAT HUD | **REJECT** for product path (wrong stack/weight vs WebView2) — watch-only | none yet |
| **microsoft/playwright** | https://github.com/microsoft/playwright | **VERIFIED** (public, API 200, `main`; playwright.dev) | **Apache-2.0** | TS/Node (+ Python bindings) browser automation across Chromium/Firefox/WebKit | `core/desktop_browser.py` automation-only; E2E tests — **never** visible browser pane | **ADOPT** as automation/test dependency (already directed by EXE plan) — keep honesty probes | none yet this pass |
| **xiaosuawa/QtWebView2** → **QtWebView** | https://github.com/xiaosuawa/QtWebView2 **301** → https://github.com/xiaosuawa/QtWebView | **VERIFIED** at canonical `xiaosuawa/QtWebView` (API 200, `master`). Old name redirects | **MPL-2.0** (API + raw `LICENSE` / `pyproject`; PyPI package name still `qtwebview2`) | Python Qt (QtPy / PySide/PyQt) QWidget embedding **wry** WebView; Win WebView2 + macOS WKWebView; JS bridge; Linux not yet | **Primary** in-Qt embed candidate for EXE-3 Built-in Browser / Web OS host | **ADAPT / ADOPT** for Windows in-Qt WebView2 (`pip install qtwebview2`) — **PENDING** Windows verification; note MPL-2.0 file-level obligations | none yet (needs Windows) |
| **qt/qtwebview** (related official) | https://github.com/qt/qtwebview | **VERIFIED** (public, API 200, `dev`) | API SPDX **NOASSERTION** (Qt licensing — not assumed here) | Official Qt WebView module (C++) | Alternative Qt module path — usually not what AYAT Python stack uses | **STUDY** only; prefer `xiaosuawa/QtWebView` for PyQt6 | none yet |
| **CefView/QCefView** | https://github.com/CefView/QCefView | **VERIFIED** (public, API 200, `main`) | **LGPL-3.0** | C++ Qt QWidget encapsulating CEF; OSR / NCW modes; Win/macOS/Linux | Would pull CEF into Qt — conflicts with EXE non-goal | **REJECT** for AYAT (+why: CEF + LGPL vs WebView2 plan) | none yet |

---

## 6. Named searches (mandatory)

| Query | Result | Status | Licence notes | Integration |
|---|---|---|---|---|
| **Obefree CC0 humanoid** | GitHub user **`Obefree`** exists (`https://github.com/Obefree`). Repos include `Obefree/3D_VR_AI_Avatar_Companion` (humanoid spatial companion; API `license: null`, no LICENSE file) and `Obefree/CardHouse` (**CC0-1.0**, Unity card tools — **not** a humanoid). Repo search `Obefree` / `Obefree humanoid` / `Obefree CC0` did **not** yield a CC0 humanoid mesh/asset repo | **NOT FOUND** (no Obefree **CC0 humanoid** artifact) | Closest humanoid: avatar companion **without** declared licence — do not treat as CC0 | Do not vendor; if needed later, use clearly licensed CC0 humanoid sources (outside this query) |
| **Ekza Studio avatar** | **FOUND:** https://github.com/ekza-space/ekza-studio — “Ekza Studio — open-source 3D modeling, rigging and character animation in the browser (three.js + React Three Fiber, VRM/VRMA-first)”. Related: `ekza-space/ekza-avatar-renderer`, `ekza-space/assets-browser`, `ekza-space/ekza-bevy-sdk` | **VERIFIED** (studio + org `ekza-space`) | API SPDX on studio: **NOASSERTION**; raw `LICENSE` text is **MIT License** (Copyright 2026 Ekza Studio contributors). Record both; do not invent a different SPDX than API. Avatar-renderer API `license: null` | **STUDY** browser VRM tooling; licence gate before copy (prefer raw MIT file + confirm SPDX). Not AYAT persona source |
| **Voice_Blobs** exact repo | **FOUND:** https://github.com/ShejalPandey/Voice_Blobs | **VERIFIED** | None declared — see §3 | **STUDY** only |

---

## 7. Recovered extra repos (top priority)

Brief STUDY vs ADOPT for transcript-recovered high-value dependencies. API checked 2026-12-09.

| Repo | URL | Status | Licence (evidence) | STUDY vs ADOPT | Notes for AYAT |
|---|---|---|---|---|---|
| **litellm** | https://github.com/BerriAI/litellm | **VERIFIED** (`BerriAI/litellm`) | API **NOASSERTION**; raw `LICENSE` = **MIT** for non-enterprise paths + separate `litellm/enterprise/` licence | **STUDY → evaluate ADOPT** as optional LLM gateway (Gap G-P2-02) | Keep `core.gemini` as facade; litellm only if multi-provider routing needs justify it |
| **OpenHands** | https://github.com/All-Hands-AI/OpenHands → **301** → https://github.com/OpenHands/OpenHands | **VERIFIED** at `OpenHands/OpenHands` | **MIT** (resolved API) | **STUDY** coding-agent / sandbox patterns | Do not replace AYAT `actions/dev_agent.py`; borrow workflow ideas only |
| **livekit/agents** | https://github.com/livekit/agents | **VERIFIED** | **Apache-2.0** | **STUDY** realtime voice-agent framework | Compare with AYAT Live voice session; ADOPT pieces only if realtime stack is chosen |
| **piper1-gpl** | https://github.com/OHF-Voice/piper1-gpl | **VERIFIED** | **GPL-3.0** | **STUDY** local TTS; **licence caution** (GPL) | Prefer MIT-lineaged TTS if vendoring; `rhasspy/piper` is archived **MIT** but superseded — decide legally before shipping |
| **silero-vad** | https://github.com/snakers4/silero-vad | **VERIFIED** | **MIT** | **ADOPT candidate** for VAD | Fits voice pipeline; integrate behind existing audio calibration skill path |
| **openWakeWord** | https://github.com/dscripka/openWakeWord | **VERIFIED** | **Apache-2.0** | **ADOPT candidate** for wake word | Replace/augment `hey_jarvis` model debt (Gap G-P2-09) with AYAT wake phrase |
| **playwright-mcp** | https://github.com/microsoft/playwright-mcp | **VERIFIED** | **Apache-2.0** | **STUDY / optional ADOPT** | Hermes blueprint: optional browser MCP adapter; keep Playwright automation-only for visible UI |
| **pyinstaller** | https://github.com/pyinstaller/pyinstaller | **VERIFIED** | API **NOASSERTION**; `COPYING.txt` = **GPL-2.0-or-later** with **Bootloader Exception** | **ADOPT** for Windows EXE packaging (EXE-4) | Standard freeze tool; respect GPL + bootloader exception when distributing |
| **0pen-Sourcer/Hearth** (Inglen) | https://github.com/0pen-Sourcer/Hearth | **VERIFIED** (public, API 200, `main`; homepage inglen.app) | **MIT** (API SPDX MIT) | One AI workspace: models/agents/tools/computer; voice + MCP topics | **STUDY** multi-surface workspace / voice-assistant patterns; **REJECT** wholesale product merge — AYAT stays emerald companion OS | recovered history link |
| **beeware/briefcase** | https://github.com/beeware/briefcase | **VERIFIED** (public, API 200, `main`) | **BSD-3-Clause** | Python → native app packaging tool | **STUDY** alternate packagers; AYAT EXE plan prefers **PyInstaller** (+ WebView2) | recovered history link |
| **Nuitka/Nuitka** | https://github.com/Nuitka/Nuitka | **VERIFIED** (public, API 200, `develop`) | **AGPL-3.0** | Python compiler to executables | **REJECT** as default packager (AGPL + stack mismatch); keep PyInstaller for EXE-4 | recovered history link |

---

## Recommended adaptation order

1. **agent-status-dashboard** (MIT, tiny) → Command Center / Office status cards.  
2. **mission-control** lineage (MIT) → panel taxonomy / cost / squad HUD (one fork only).  
3. **CrewSpace** (MIT) → office / org / heartbeat concepts.  
4. **voiceorbs** + **voice-orb-visualizer** (MIT) → finish 7-state + orb physics on `visual/` / SupportOrb.  
5. **xiaosuawa/QtWebView** (`qtwebview2`, MPL-2.0) + WebView2 samples → EXE-3 in-Qt browser on Windows.  
6. **silero-vad** / **openWakeWord** → voice honesty upgrades.  
7. **hermes-agent** / **crewAI** / **agno** / **langgraph** → selective orchestration patterns only.  
8. **ARPAHLS/avatar** / **lochara** / **ekza-studio** → avatar R&D after orb path is stable; skip unlicensed milady assets.  
9. **Atlas** / **agency** / **Voice_Blobs** → study-only until licence OK.  
10. **REJECT** CEF / QCefView / Servo / Tauri-as-shell for product EXE.

---

## Honesty log

| Claim | Evidence |
|---|---|
| Mandatory leftover + desktop URLs exist | GitHub API **200** for each listed owner/repo on 2026-12-09 (except `xiaosuawa/QtWebView2` → **301** to `xiaosuawa/QtWebView`, still public) |
| No mandatory URL was PRIVATE | `private: false` on all verified rows |
| Licences not invented | SPDX from API and/or first lines of raw LICENSE; `null` / `NOASSERTION` called out explicitly |
| Obefree CC0 humanoid | **NOT FOUND** |
| Modest hijab VRM (VRoid Hub “Cover Girl” etc.) | **FOUND** but **REJECT vendor** — creator terms: Redistribution **Do not allow**, Alterations **Do not allow** (not CC0/MIT redistributable for AYAT tree) |
| Ekza Studio avatar | **FOUND** `ekza-space/ekza-studio` (+ related avatar repos) |
| Generic CC0 VRM packs (Polygonal Mind / ToxSam registry) | **STUDY** — licensed CC0 but **wrong persona** (not modest Muslim companion); do not force-fit as AYAT face |
| Voice_Blobs exact | **FOUND** `ShejalPandey/Voice_Blobs` |
| Integration | Research map only this pass — no new upstream vendor merge |
| Tests | **none yet** for upstream clones in this documentation pass |

---



---

## 8. Companion / VRM / UI standouts (2026-12-09 pass — user-ranked)

Evidence via GitHub API `GET /repos/{owner}/{repo}` this session. Licence = API `license.spdx_id` unless noted.

| Rank | Repo | URL | Status | Licence | What AYAT takes | Decision |
|---|---|---|---|---|---|---|
| 1 | AIRI | https://github.com/moeru-ai/airi | VERIFIED | MIT | Full companion loop (voice, VRM/Live2D, desktop/web) as **pattern** only | **STUDY** — do not replace AYAT backend |
| 2 | Desktop Kanojo | https://github.com/lshhhhhhh/desktop-kanojo | VERIFIED | Apache-2.0 | Memory + desktop presence + streaming voice UX | **STUDY** |
| 3 | Hannah | https://github.com/Vanth-Labs/hannah | VERIFIED | MIT | 3D humanoid + gestures + desktop overlay packaging | **ADAPT patterns** |
| 4 | XiaokeAI | https://github.com/liupig/xiaokeai | VERIFIED | Apache-2.0 | Multi-format character (VRM/MMD/Live2D) | **STUDY** |
| 5 | ARPAHLS/avatar | https://github.com/ARPAHLS/avatar | VERIFIED | MIT | VRM + audio-reactive motion | **ADAPT** (already in §2) |
| 6 | Warashi | https://github.com/inni918/warashi | VERIFIED | NOASSERTION | Proactive companion UX / barge-in | **STUDY** (licence unclear for vendor) |
| 7 | Skigim Mission Control | https://github.com/Skigim/mission-control | **404** | — | Listed URL not a public repo | **NOT FOUND** — use mission-control-v2 / CapriCompanion |
| 8 | CrewSpace | https://github.com/priyansh19/CrewSpace | VERIFIED | MIT | Office coworker layout | **ADAPT** (in tree) |
| 9–11 | React Bits / Magic UI / Motion Primitives | — | VERIFIED prior | MIT / Commons Clause on Bits | Motion polish | **ADAPT selected** — check Commons Clause on Bits |
| 12 | three-vrm-lip-sync | https://github.com/vlapky/three-vrm-lip-sync | VERIFIED | MIT | Audio → VRM visemes | **STUDY** (npm package uses top-level await; breaks Vite chrome87 target). AYAT drives aa/ih/ou/ee/oh from `audioLevel` in `VrmCompanion.tsx` + `@pixiv/three-vrm` |
| 13 | CopilotKit | https://github.com/CopilotKit/CopilotKit | VERIFIED prior | MIT | Agent UI / approvals | **STUDY** |
| 14 | React Flow | https://github.com/xyflow/xyflow | VERIFIED prior | MIT | Agent graphs | **STUDY** / selective |
| 15 | React Grid Layout | https://github.com/react-grid-layout/react-grid-layout | VERIFIED prior | MIT | Draggable workspace | **STUDY** |

### AYAT area → reference mapping (active)

| AYAT area | Primary refs | In-tree destination |
|---|---|---|
| Full companion UX | AIRI, Desktop Kanojo, Warashi | `ConversationPanel`, voice pipeline — **patterns only** |
| 3D female humanoid | Hannah, XiaokeAI, Three-VRM, R3F, Drei | `AyatCore3D.tsx` procedural + optional `VrmCompanion.tsx` |
| Face / lip-sync | three-vrm-lip-sync, TalkingHead | VRM path + procedural lips from `audioLevel` |
| Voice UI states | SupportOrb + Motion | `SupportOrb.tsx`, Command Center state pills |
| Coworker office | CrewSpace, Atlas, React Flow | `OrganisationOffice.tsx` |
| Agent ops | Skigim MC, CopilotKit, Mission Control | `CommandCenter.tsx` |
| Main UI polish | shadcn patterns, Magic UI, Motion Primitives | `ayat.css`, `MotionShell.tsx` |

**Honesty:** Default home is **humanoid companion**, not particle nebula. Particle / VXE orb is **support-only**. Badge is `API ONLINE · AUTHED` / `AUTH REQUIRED`, never fake `BACKEND CONNECTED`. Licensed modest hijab VRM remains user-supplied at `static/os/avatars/ayat.vrm` (no forbidden VRoid redistrib).




## 9. Conversation-history companion / UI appendix (recovered links)

These repos appeared in AYAT research/chat history beyond the original mandatory six + avatar leftovers. Status from GitHub API this pass where noted; otherwise **STUDY** until SPDX confirmed. AYAT does **not** replace its PyQt6 shell with Electron/Live2D-only stacks.

| Repo | URL | Licence (API) | Decision | AYAT use |
|---|---|---|---|---|
| Open-LLM-VTuber | https://github.com/Open-LLM-VTuber/Open-LLM-VTuber | **NOASSERTION** / Other | **STUDY** voice+Live2D UX; do not vendor without licence clarity | Voice barge-in / avatar loop patterns vs ConversationPanel |
| CapriCompanion | https://github.com/ACE07X/CapriCompanion | **MIT** | **STUDY** Windows local companion + approval-gated PC actions | EXE packaging / approval UX vs Terminal approved path |
| companion-desktop | https://github.com/companion-lab/companion-desktop | **MIT** | **STUDY** VRM overlay + plugins/MCP | Overlay ideas vs gui Browser/Web OS Host — keep PyQt6 |
| React Bits / Magic UI / Motion Primitives | (see §8) | MIT / Commons Clause on Bits | **ADAPT selected** (already) | MotionShell / ayat.css polish |
| CopilotKit / React Flow / React Grid Layout | (see §8) | MIT | **STUDY** / selective | Agent graphs / workspace widgets — not required for CC v1 |
| Live2D stack (pixi-live2d-display, CubismWebSamples, PPet, …) | various | mixed | **STUDY**; AYAT humanoid path is SVG/Three-VRM, not Live2D-default | Optional later surface |
| UI kits (shadcn, Lobe UI, Assistant UI, Open WebUI, …) | various | mixed | **STUDY**; AYAT keeps bespoke emerald/champagne glass | Chat/layout patterns only |
| Chart/desktop libs (recharts, xterm.js, dnd-kit, …) | various | mostly MIT | **STUDY** / adopt when a screen needs them | Terminal already custom; avoid drive-by deps |
| FRIDAY-Voice-Assistant | https://github.com/Simanto101/FRIDAY-Voice-Assistant | **API inaccessible this session** | **STUDY** when grant available | Voice+avatar viz reference |

**Rule:** History recovery does not force integration. Prefer MIT/Apache patterns; reject AGPL/unclear licence for vendoring; never swap AYAT backend for AIRI/Open-LLM-VTuber wholesale.


## Verification log (2026-12-09 Asia/Calcutta)

Commands run on agent host (pass):

- `tools/test_screen_matrix.py`
- `tools/test_companion_portrait.py`
- `tools/test_listen_command_speak_smoke.py`
- `tools/test_voice_e2e_separate_systems.py`
- `tools/test_human_neural_voice.py`
- `tools/test_plugin_catalog.py`
- `tools/test_desktop_browser_embed.py` → honest `UNSUPPORTED_OS`
- `tools/test_web_3d_os.py` → humanoid Command Center + AUTHED badge

Pattern adaptations now in tree (not full upstream vendor):

| Upstream pattern | AYAT evidence |
|---|---|
| CrewSpace / Mission Control / Agency office | `OrganisationOffice.tsx` + `OrganisationOfficePage` (depts, profiles, relationships, kanban, delegate, events) |
| agent-status-dashboard tiles | `CommandCenter.tsx` agents/approvals + ORIN presence |
| VoiceOrbs 7-state | `SupportOrb.tsx` / `gui/support_orb.py` **support-only** |
| AIRI / Hannah / ARPAHLS companion | `ModestCompanionPortrait.tsx` + `gui/companion_portrait.py` + optional `VrmCompanion.tsx` |
| playwright | automation + E2E tests (never visible browser pane) |
| WebView2 / qtwebview2 | probe + Browser page TRY EMBED; Windows verification still required |


## Implementation progress

| Item | State |
|---|---|
| Dashboard primary six (CrewSpace, Atlas, mission-control×2, agency, agent-status-dashboard) | API/README verified earlier; retained and re-checked 2026-12-09 |
| Voiceorbs / Voice_Blobs / blob-2 naming | Verified; AYAT **SupportOrb** + motion chrome = **PARTIAL** voiceorbs-pattern adaptation (not full gallery vendor) |
| Avatar + agent-framework + desktop webview mandatory leftovers | **Filled** in §§2–5 this pass |
| Obefree / Ekza / Voice_Blobs searches | Recorded in §6 |
| Recovered extras (litellm, OpenHands, livekit/agents, piper1-gpl, silero-vad, openWakeWord, playwright-mcp, pyinstaller) | §7 STUDY/ADOPT notes |
| Human listen/speak (§3b edge-tts, OpenAI TTS/Whisper, Web Speech) | **INTEGRATED** dual-surface — `providers/tts_edge.py`, `tts_openai.py`, `voice_pipeline` ladder, ConversationPanel live mic; suite `tools/test_human_neural_voice.py` |
| Code adaptation from this map | Voice engines **done**; humanoid-first CC + optional Three-VRM/lip-sync **in tree**; remaining STUDY rows as marked |
| EXE WebView2 embed (`qtwebview2`) | Still **pending Windows** per `AYAT_DESKTOP_EXE_PLAN.md` EXE-3 |
| Upstream automated tests | Voice neural suite run; full upstream clone suite **not** run in docs pass |

## 10. Full user-listed companion / 3D / Live2D / office / UI / animation census (2026-12-09)

Evidence: GitHub REST `GET /repos/{owner}/{repo}` this session. **404** rows are honest — the exact URL from the research list is not a public repo under that owner/name. Decisions respect AYAT architecture (PyQt6 shell, emerald/champagne UI, humanoid-first companion, no fake CONNECTED).

| Repo | URL | Licence (API) | Functionality | Decision | AYAT destination |
|---|---|---|---|---|---|
| AIRI | https://github.com/moeru-ai/airi | **MIT** | Full companion voice/avatar/desktop/web | STUDY — do not replace AYAT backend | ConversationPanel + voice pipeline patterns |
| Desktop Kanojo | https://github.com/lshhhhhhh/desktop-kanojo | **Apache-2.0** | Windows Live2D + memory + voice | STUDY | Memory + desktop presence UX |
| Hannah | https://github.com/Vanth-Labs/hannah | **MIT** | 3D humanoid + gestures + tools | ADAPT patterns | AyatCore3D / VrmCompanion / gui companion |
| XiaokeAI | https://github.com/liupig/xiaokeai | **Apache-2.0** | VRM/MMD/GLB/Live2D desktop pet | STUDY | Multi-format avatar research |
| ARPAHLS Avatar | https://github.com/ARPAHLS/avatar | **MIT** | VRM overlay + lip-sync | ADAPT (see §2) | gui overlay / VRM lip-sync |
| Warashi | https://github.com/inni918/warashi | **NOASSERTION** | Open-LLM-VTuber Live2D companion | STUDY; licence unclear for vendor | Proactive / barge-in UX |
| Open-LLM-VTuber | https://github.com/Open-LLM-VTuber/Open-LLM-VTuber | **NOASSERTION** | Voice + Live2D VTuber stack | STUDY; licence unclear | Voice barge-in patterns |
| Hermes Avatar | https://github.com/Nurulaev/hermes-avatar | **MIT** | VRM desktop avatar for Hermes | STUDY | VrmCompanion packaging ideas |
| Firefly Studio | https://github.com/erishen/firefly-studio | **MIT** | 3D human desktop assistant Electron | STUDY; reject Electron shell | 3D companion UX |
| Miko | https://github.com/onereality-ai/Miko | **GPL-3.0** | 3D companion + emotions + lip-sync | REJECT vendor (GPL); STUDY UX | Emotion/lip-sync UX notes only |
| NovaAI | https://github.com/Click2x/NovaAI | **GPL-3.0** | Floating orb + VRM | REJECT vendor (GPL); STUDY | Orb vs SupportOrb honesty |
| Lyra Companion | https://github.com/DFelps/lyra-companion | **null** | Local voice/memory companion | STUDY until licence | Memory loop |
| AniCompanion | https://github.com/catsmice/AniCompanion | **NOASSERTION** | Desktop VRM agent face | STUDY | VRM expressions |
| Tsuma | https://github.com/Rukafuu/tsuma | **NOASSERTION** | Live2D/VRM AI character | STUDY | Character control loop |
| Persona Motion Studio | https://github.com/Seravielle-de-Lochan/persona-motion-studio | **NOASSERTION** | VRM pose/animation editor + MCP | STUDY; licence unclear | Custom gestures / VRMA |
| XLunar AI Avatar | https://github.com/iamenahs/xlunar-ai-avatar | **NOASSERTION** | 3D avatar speech renderer | STUDY | Face/gesture renderer |
| CapriCompanion | https://github.com/ACE07X/CapriCompanion | **MIT** | Windows local companion | STUDY | EXE + approval UX |
| companion-desktop | https://github.com/companion-lab/companion-desktop | **MIT** | VRM overlay + plugins/MCP | STUDY | Overlay vs PyQt6 Web OS |
| three-vrm-lip-sync | https://github.com/vlapky/three-vrm-lip-sync | **MIT** | Audio→5 visemes | STUDY (TLA breaks Vite chrome87); AYAT uses audioLevel path | VrmCompanion.tsx |
| FRIDAY (Simanto101) | https://github.com/Simanto101/FRIDAY-Voice-Assistant | **404** | Listed URL returns API 404 | NOT FOUND as given URL | Recorded; nearby names exist under other owners — do not invent match |
| Skigim Mission Control | https://github.com/Skigim/mission-control | **404** | Listed URL returns API 404 / search empty | NOT FOUND | Use mission-control-v2 / CapriCompanion / ant3869 for local MC patterns |
| Three.js | https://github.com/mrdoob/three.js | **MIT** | 3D engine | ADOPT via @types/three / three dep | AyatCore3D / VrmCompanion |
| React Three Fiber | https://github.com/pmndrs/react-three-fiber | **MIT** | React Three renderer | ADOPT | @react-three/fiber in dashboard/web |
| Drei | https://github.com/pmndrs/drei | **MIT** | R3F helpers | ADOPT | @react-three/drei |
| Three-VRM | https://github.com/pixiv/three-vrm | **MIT** | VRM load/animate | ADOPT | @pixiv/three-vrm |
| TalkingHead | https://github.com/met4citizen/TalkingHead | **MIT** | Talking 3D + lip-sync | STUDY / ADAPT patterns | Face/viseme timing |
| Avatarz | https://github.com/payner35/avatarz | **MIT** | Browser lip-sync head | STUDY | Web Audio lip-sync |
| HeadAudio | https://github.com/met4citizen/HeadAudio | **MIT** | Audio→visemes | STUDY | Viseme processor |
| HeadTTS | https://github.com/met4citizen/HeadTTS | **MIT** | TTS + viseme timestamps | STUDY | TTS timing vs Edge/OpenAI ladder |
| VRM Waifu Lip Sync | https://github.com/XessX/vrm-waifu-lipsync | **MIT** | Mic-driven VRM mouth | STUDY | Mic→mouth |
| React Three Examples | https://github.com/pmndrs/react-three-examples | **MIT** | R3F examples | STUDY | Effects reference |
| Pixi Live2D Display | https://github.com/guansss/pixi-live2d-display | **MIT** | Live2D in web | STUDY; AYAT humanoid-first not Live2D-default | Optional later surface |
| Cubism Web Samples | https://github.com/Live2D/CubismWebSamples | **NOASSERTION** | Official Live2D samples | STUDY; Cubism licence separate | Do not vendor Cubism SDK casually |
| L2D Widget | https://github.com/hacxy/l2d-widget | **MIT** | Page Live2D widget | STUDY | Optional widget |
| Live2D Web | https://github.com/Heonys/live2d-web | **MIT** | Unofficial Cubism runtime | STUDY | Web Live2D |
| PPet | https://github.com/zenghongtu/PPet | **MIT** | Desktop Live2D pet | STUDY | Desktop pet UX |
| CrewSpace | https://github.com/priyansh19/CrewSpace | **MIT** | AI coworker office | ADAPT in tree | OrganisationOffice |
| Atlas | https://github.com/DCode-v05/Atlas | **null** | Agent departments | STUDY until licence | Org hierarchy |
| Mission Control V2 | https://github.com/diosastudio/mission-control-v2 | **MIT** | Agent missions dashboard | ADAPT patterns | CommandCenter |
| Agent Status Dashboard | https://github.com/andybaran/agent-status-dashboard | **MIT** | Agent status tiles | ADAPT in tree | CC agent tiles |
| Mission Control Dashboard | https://github.com/crates/mission-control-dashboard | **MIT** | Ops dashboard fork | ADAPT after consolidate | Same lineage as v2 |
| Agent Office | https://github.com/Munizada/agent-office | **MIT** | 3D office for coding agents | STUDY | 3D office viz ideas |
| Personal Mission Control | https://github.com/ant3869/mission-control | **null** | Tasks/approvals/sessions | STUDY until licence | Ops dashboard |
| AgentMonitor | https://github.com/Ericonaldo/AgentMonitor | **null** | Live agent activity | STUDY until licence | Monitor panel |
| Agency | https://github.com/christag/agency | **AGPL-3.0** | Agent org interface | STUDY; REJECT casual copy (AGPL) | Pipeline stages |
| CopilotKit | https://github.com/CopilotKit/CopilotKit | **MIT** | Agent UI / tools / approvals | STUDY / selective | Approvals UX |
| React Flow | https://github.com/xyflow/xyflow | **MIT** | Workflow graphs | STUDY / selective | Agent graph |
| Agno | https://github.com/agno-agi/agno | **Apache-2.0** | Multi-agent runtime | STUDY | core/tasks patterns |
| Hermes Agent | https://github.com/NousResearch/hermes-agent | **MIT** | Autonomous agent | ADAPT selective | Hermes blueprint |
| React Bits | https://github.com/DavidHDev/react-bits | **NOASSERTION** | Animated React components; Commons Clause caution | ADAPT selected only after licence check | Motion polish |
| Magic UI | https://github.com/magicuidesign/magicui | **MIT** | Animated UI effects | ADAPT selected | ayat.css / MotionShell |
| Motion Primitives | https://github.com/ibelick/motion-primitives | **MIT** | Animated primitives | ADAPT selected | Transitions |
| Animate UI | https://github.com/imskyleen/animate-ui | **NOASSERTION** | Animated components | STUDY | UI motion |
| Kokonut UI | https://github.com/kokonut-labs/kokonutui | **MIT** | AI chat components | STUDY | Chat chrome |
| UI Layouts | https://github.com/ui-layouts/uilayouts | **MIT** | Interactive effects | STUDY | Effects |
| shadcn/ui | https://github.com/shadcn-ui/ui | **MIT** | Composable UI | STUDY patterns; AYAT keeps bespoke theme | Primitives inspiration |
| Lobe UI | https://github.com/lobehub/lobe-ui | **MIT** | AIGC UI kit | STUDY | AI app chrome |
| Assistant UI | https://github.com/assistant-ui/assistant-ui | **MIT** | Chat/streaming/tool UI | STUDY | ConversationPanel patterns |
| LobeHub | https://github.com/lobehub/lobehub | **NOASSERTION** | Full AI chat product | STUDY; do not merge product | Agent chat UX |
| Open WebUI | https://github.com/open-webui/open-webui | **NOASSERTION** | Self-hosted chat UI | STUDY | Workspace UX |
| AnythingLLM | https://github.com/Mintplex-Labs/anything-llm | **MIT** | AI workspaces/docs | STUDY | Memory/docs UX |
| Jan | https://github.com/janhq/jan | **NOASSERTION** | Desktop AI app | STUDY | Desktop packaging UX |
| Khoj | https://github.com/khoj-ai/khoj | **AGPL-3.0** | Personal AI knowledge | REJECT vendor (AGPL); STUDY UX | Memory search UX |
| Dify | https://github.com/langgenius/dify | **NOASSERTION** | Visual AI workflows | STUDY | Workflow builder ideas |
| Langflow | https://github.com/langflow-ai/langflow | **MIT** | Visual agent builder | STUDY | Agent graphs |
| Motion | https://github.com/motiondivision/motion | **MIT** | React animation | ADOPT/ADAPT | dashboard motion |
| GSAP | https://github.com/greensock/GSAP | **null** | Animation timelines | STUDY; check GreenSock licence for commercial | Advanced timelines |
| React Spring | https://github.com/pmndrs/react-spring | **MIT** | Spring animations | STUDY | Natural motion |
| Rive React | https://github.com/rive-app/rive-react | **MIT** | Interactive character UI | STUDY | 2D character polish |
| Lottie Web | https://github.com/airbnb/lottie-web | **MIT** | Vector animations | STUDY | Micro-animations |
| tsParticles | https://github.com/tsparticles/tsparticles | **MIT** | Particles | STUDY; SupportOrb already custom | Background only — not hero |
| Postprocessing | https://github.com/pmndrs/postprocessing | **Zlib** | 3D bloom/glow | STUDY; avoid neon clutter | Optional VRM polish |
| Theatre.js | https://github.com/theatre-js/theatre | **Apache-2.0** | Timeline editor | STUDY | Gesture timing |
| Motion Canvas | https://github.com/motion-canvas/motion-canvas | **MIT** | Programmatic motion graphics | STUDY | Explainers |
| Auto Animate | https://github.com/formkit/auto-animate | **MIT** | Auto UI transitions | STUDY / optional | List transitions |
| React Grid Layout | https://github.com/react-grid-layout/react-grid-layout | **MIT** | Draggable widgets | STUDY / selective | Command Center widgets |
| Dnd Kit | https://github.com/clauderic/dnd-kit | **MIT** | Drag-and-drop | STUDY | Office/kanban DnD |
| Recharts | https://github.com/recharts/recharts | **MIT** | Charts | STUDY when needed | Monitor charts |
| Nivo | https://github.com/plouc/nivo | **MIT** | Charts | STUDY | Analytics |
| Apache ECharts | https://github.com/apache/echarts | **Apache-2.0** | Advanced charts | STUDY | Monitor |
| Visx | https://github.com/airbnb/visx | **MIT** | Custom viz | STUDY | Custom charts |
| xterm.js | https://github.com/xtermjs/xterm.js | **MIT** | Web terminal | STUDY; Terminal page already custom | Optional web terminal upgrade |
| uibrik / UIArchives | https://uiarchives.com/collections/react-animation-libraries | **n/a (site)** | AI-agent animated React collection via MCP | STUDY; verify repo+licence before adopt | Component discovery only |

### Census notes

- **Already in §§1–9** rows are repeated here only so the user-facing ranked list is fully accounted in one table.
- **GPL-3.0** (Miko, NovaAI) and **AGPL** (Agency, Khoj): study UX only — do not vendor into AYAT.
- **Live2D default path rejected** for AYAT hero: humanoid SVG + optional Three-VRM remains primary; Live2D repos are optional later surface.
- **Simanto101/FRIDAY-Voice-Assistant** and **Skigim/mission-control**: API **404** this session; do not invent replacements as if they were those URLs.
- **React Bits**: API `NOASSERTION` + Commons Clause caution — adapt selected patterns only after redistribution check.
- Test evidence for this census: API verification only; no full upstream clone suite.

# AYAT — Phase Zero Repository Audit

**Repository:** `https://github.com/tarikk786786/ayat`  
**Baseline commit (rollback point):** `3c52bfae15cb69f176b8cb5ae53dd50b484d7410` (`main`)  
**Audit branch:** `cursor/master-audit-architecture-705a`  
**Audit date:** 2026-12-09 (Asia/Calcutta)  
**Audit type:** Static source inspection + local baseline test run. Claims below are evidence-bound.

---

## 1. Executive summary

AYAT is a multi-surface Personal AI Companion adapted from the Mark LVIII desktop-assistant foundation. It already contains substantial real code: a PyQt6 desktop HUD, a FastAPI + React/Three.js web OS, Gemini Live voice on desktop, a separate web conversation path, provider routing, emotion/voice routers, SQLite stores, skills/actions, ORIN task records, and many dashboard APIs.

**The principal risk is not missing modules.** It is that several adjacent modules implement overlapping responsibilities without one end-to-end control plane:

| Claimed system | Reality on `main` |
|---|---|
| ORIN “control plane” | Specialist agent metadata + SQLite task CRUD + autonomy verb classifier. Does **not** plan, select models, invoke tools, or run TaskEngine. |
| Brain orchestrator | Real routing table + cooldown metrics + destructive-tool gate. Used by web chat; desktop Live path is separate. Local Ollama needs an API key env filter bug (fixed only on unmerged PR #1). |
| TaskEngine (`core/tasks/`) | Real background worker for desktop. **Disconnected** from dashboard `/api/tasks`. |
| MCP center | SQLite registry with pre-seeded `ACTIVE`/`READY` rows. No stdio/HTTP MCP protocol client. |
| Automations run | Marks `last_run` and pushes a notification. Does **not** execute the configured action. |
| Skill “test” | Returns whether manifest status is `READY`. Does not invoke skill logic. |

Unmerged draft PRs already address part of this (PR #1 runtime/security bridge, PR #2 multilingual Whisper mic). They are **not** on `main`.

---

## 2. Repository structure

### Top-level layout

| Path | Role | Approx. scale |
|---|---|---|
| `main.py` | Desktop voice session (Gemini Live), dashboard serve, monitors | ~3.1k lines |
| `ui.py` | `JarvisUI` bridge / Qt entry re-exports | ~0.4k |
| `core/` | Brain, ORIN, voice, emotion, tasks, store, smart home, capabilities | ~28k py lines / 91 files |
| `gui/` | PyQt6 window, pages, HUD, theme | ~13k / 13 files |
| `dashboard/server.py` | FastAPI HTTP+WS backend | ~2.2k |
| `dashboard/web/` | React + R3F 3D OS frontend | App + ~10 components |
| `providers/` | STT/TTS/LLM adapters + engine pipeline | ~6.2k / 15 files |
| `actions/` | Desktop tool implementations | ~14.5k / 24 files |
| `plugins/` | Optional plugin loader (template only) | minimal |
| `memory/` | JSON long-term memory + config manager | ~1.2k |
| `agents/` | TaskEngine agent profiles (`general.md`, `researcher.md`) | 2 files |
| `skills/` | Skill manifests + adapters | small |
| `tools/` | Test harnesses | 14 scripts |
| `docs/` | Bible, ledger, smart-home, avatar, project-intelligence | — |
| `config/` | Icons / package init (secrets are git-ignored) | — |
| `data/obsidian_vault/` | Markdown knowledge vault | — |
| `models/` | Bundled face/hand models | — |

### Frontend architecture

1. **Desktop (`gui/` + `ui.py`):** Qt main thread; 15 subsystem pages in `gui/pages.py`; theme in `gui/theme.py` (Emerald / Champagne Gold).
2. **Web OS (`dashboard/web/src/`):** React 18 + Three.js/R3F avatar (`AyatCore3D`), floating windows, ConversationPanel, Music/SmartHome/Marketplace/Capability centers, OsWorkspaces panels.
3. **Legacy static:** `dashboard/static/` still present for phone/older HTML paths.

### Backend architecture

- Single FastAPI app constructed inside `dashboard/server.py` (`DashboardServer`).
- Auth: Bearer tokens, device pairing, rate limits, optional TLS cert generation.
- Persistence: `memory/ayat_os.db` via `core/ayat_store.py`, ORIN tables, `core/migrations.py` / `event_bus`, JSON `memory/long_term.json`.

### AI / model integrations

- Desktop: Gemini Live native audio (`main.py` + `providers/engine_pipeline.py`).
- Web chat: `core/conversation_engine.chat_turn` → OpenAI-compatible chain → Gemini text → local companion fallback.
- Registry: `PROVIDER_REGISTRY` in `brain_orchestrator.py` (Groq, OpenRouter, NVIDIA, DeepSeek, HF, AIMLAPI, Gemini, OpenAI, Anthropic, Sarvam, Ollama).

### Agent architecture (current)

- Logical specialists declared in `orin_control_plane.SPECIALIST_AGENTS` (ORIN, NOVA, VESK, LUMA, KIRA, DASH, LOOP).
- Actual TaskEngine profiles: `agents/general.md`, `agents/researcher.md`.
- No process-per-agent; no delegation runtime on `main`.

### Voice architecture

- Desktop: Gemini Live mic/speaker loops in `main.py`; optional wake word; providers for STT/TTS.
- Web: ConversationPanel uses browser `SpeechRecognition` with `lang='en-IN'` on `main`; synthesize/transcribe APIs exist; PR #2 replaces mic with MediaRecorder + Whisper.

### Memory architecture

- Working/session: conversation messages in SQLite (`ayat_store`).
- Personal long-term: JSON categories in `memory/memory_manager.py` (identity, preferences, projects, relationships, wishes, notes).
- Knowledge vault: Obsidian-compatible markdown under `data/obsidian_vault`.
- No vector DB / graph memory on baseline. Multiple stores; not one retrieval contract.

### Security

- Bearer auth on `/api/*`.
- Destructive tool names gated in `BrainOrchestrator.validate_tool_permission` **in unit tests only** — Live tool path uses `core/confirm.py` (desktop). Do not treat the orchestrator gate as runtime coverage.
- Smart-home / terminal / capability adapt accepted **client-supplied** `approved` booleans on `main` (fail-open if client lies). **Closed on this branch** by forcing `approved=False` server-side.
- Secret redaction helpers exist (`desktop_services.redact_secrets`, observability export); `secretstore.protect` can still fail-open to plaintext if crypto is unavailable.
- Deep-dive notes: `docs/AYAT_AUDIT_FOLLOWUPS.md`.

---

## 3. Runtime execution maps

### A. Web text chat (works with limitations)

```
ConversationPanel.sendMessage
  → POST /api/chat (Bearer + rate limit)
  → conversation_engine.chat_turn
      → emotion_engine + voice_router.detect_language
      → ayat_store history
      → brain_orchestrator.route_task + build_provider_chain
      → httpx OpenAI-compatible / gemini.text / local fallback
      → persist messages + log_event
  → optional POST /api/voice/synthesize for TTS playback
```

**Not involved:** ORIN, TaskEngine, MCP client, skill execution.

### B. Desktop Live voice (separate transport)

```
main.py asyncio session
  → Gemini Live realtime audio
  → tool calls into actions/*.py (worker threads)
  → gui via JarvisUI thread-safe methods
  → TaskEngine via core.tasks.desktop when background_tasks used
```

### C. Web mic on `main` (limited)

```
toggleMic → browser SpeechRecognition (en-IN)
  → interim/final transcript → sendMessage → /api/chat
```

`/api/voice/transcribe` exists but is not the default mic path on `main`.

### D. Dashboard tasks (disconnected from execution)

```
POST /api/tasks → orin_control_plane.create_task (SQLite row)
POST /api/tasks/{id}/approve → SQL UPDATE status='APPROVED' only
```

No enqueue into `TaskEngine`. No specialist run. No verification.

### E. Automations (simulated completion)

```
POST /api/automations/{id}/run
  → mark_automation_run + push_notification
  → return {"ok": true}
```

Configured `action_json` is not executed.

### F. MCP (registry only)

```
GET/POST /api/mcp → ayat_store list/register/toggle
```

No initialize handshake, no tool call, no health probe.

---

## 4. Baseline test results (this environment)

Recorded under `docs/audit-baseline/`.

| Check | Result | Notes |
|---|---|---|
| `python3 -m compileall core tools memory providers actions plugins` | PASS | |
| Module imports (13 core modules) | PASS | |
| `tools/test_ayat_suite.py` | **6/6 PASS** | After installing PyQt6 + libEGL |
| `tools/test_brain_and_factory.py` | **4/4 PASS** | Needed `python-multipart` |
| `tools/test_voice_pipeline.py` | **20/20 PASS** | Fallbacks without Sarvam/Azure keys |
| `tools/test_pronunciation.py` | PASS | |
| `tools/test_audio_intelligence.py` | FAIL | No real PortAudio devices in VM |
| Playwright E2E suites | NOT RUN | `playwright` installed late; browsers not installed in this pass |
| Windows desktop smoke | NOT RUN | Linux cloud agent |

**Rollback:** clean `main` at `3c52bfa`. Branch work must not force-push `main`.

---

## 5. Open unmerged work (context, not baseline)

| PR | Branch | Intent | On `main`? |
|---|---|---|---|
| [#1](https://github.com/tarikk786786/ayat/pull/1) | `fix/ayat-runtime-unification` | Local LLM keyless routing; ORIN approve→TaskEngine; fail-closed approvals; branding/docs | No (draft) |
| [#2](https://github.com/tarikk786786/ayat/pull/2) | `fix/voice-recognition-accuracy` | MediaRecorder + cached Whisper multilingual STT | No (draft) |

These PRs align with Phase C/F priorities and should be reviewed/adapted rather than reinvented.

---

## 6. Technical inconsistencies

1. **Branding drift:** `readme.md` still opens as MARK LVIII / FatihMakes; `AYAT_ARCHITECTURE.md` / Bible / AGENTS.md identify AYAT / Tarik Islam. `setup.py` still says MARK LIV in places.
2. **Competing decision-makers:** Live Gemini tools vs `conversation_engine` vs ORIN records vs TaskEngine profiles.
3. **False readiness labels:** MCP `ACTIVE`/`READY`, skill test = manifest READY, automation run = notification only.
4. **Dual memory:** JSON long-term vs SQLite conversations vs Obsidian vault — no unified retrieval API.
5. **Client `approved` trust** on smart-home, terminal, capabilities, tasks (main).
6. **Local Ollama filtered out** of provider chain when `env_key` empty (main).
7. **Adaptation matrix overstates** MCP/agent ecosystem as “IMPLEMENTED” relative to runtime reality.
8. **Token naming:** session still accepts `jarvis_token` alongside `ayat_token`.

---

## 7. Preserve list (do not rewrite)

- Desktop Gemini Live session architecture in `main.py`
- Qt threading rules in `AGENTS.md`
- Emerald/Champagne visual identity
- Emotion + Islamic knowledge + pronunciation pipelines
- `core/tasks/engine.py` singleton pattern
- Provider adapter package shape
- Existing actions/* tools
- Auth/rate-limit/redaction patterns that already work
- SQLite + JSON lightweight storage default

---

## 8. Phase Zero conclusion

AYAT is a **real, substantial product codebase** with verified pieces (suite, brain routing unit tests, voice routing/synthesis fallbacks, GUI pages). It is **not yet** a unified Personal AI OS control plane. Phase One must promote ORIN into the single orchestration façade over brain + TaskEngine + permissions, without discarding working surfaces.

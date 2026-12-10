# AYAT Runtime Audit & Repair Plan

Repository: tarikk786786/ayat
Branch audited: main at 3c52bfae15cb69f176b8cb5ae53dd50b484d7410
Repair branch: fix/ayat-runtime-unification
Audit type: Static source inspection. No claim of runtime validation unless a test is explicitly recorded below.

## Executive summary

AYAT is a multi-surface personal AI companion built on the Mark LVIII desktop-assistant foundation. It contains a PyQt6 desktop app, a FastAPI/React workspace, a Gemini Live desktop voice path, a separate web conversation path, a multi-provider brain router, an ORIN specialist control plane, a background task engine, emotion and language routing, memory, skills, actions, providers, and device integrations.

The principal risk is not lack of modules. It is that several modules implement adjacent responsibilities without a single end-to-end execution path. The priority is to connect existing systems, not add another parallel framework.

## Confirmed source-level findings

### 1. Local model routing defect — repaired on this branch

BrainOrchestrator.build_provider_chain() previously required an API key for every OpenAI-compatible provider. The Ollama registry entry has an empty env_key, so a normal local Ollama/LM Studio-compatible server was never included in the conversation failover chain.

Repair: include local providers without a cloud API key; use a local placeholder bearer value for compatible clients; respect OLLAMA_BASE_URL and OLLAMA_MODEL; respect saved local-only mode and saved local model selection in conversation_engine.py; respect configured active-provider preference.

A local server still needs to be installed, running, and have the selected model pulled. The code does not claim that a local endpoint is reachable merely because it is configured.

### 2. Conversation paths are separate

The desktop voice session in main.py and the web path (ConversationPanel.tsx → /api/chat → core/conversation_engine.py) are distinct transports. They should remain separate at the UI/audio layer but converge on shared services for provider selection, personality prompt construction, memory, emotion and language context, tool permissions, and event/audit reporting.

Do not replace Gemini Live with a text-only request loop. Gemini Live is a separate real-time multimodal capability and should remain available as a conversation transport.

### 3. ORIN task records and background task execution are separate

core/orin_control_plane.py stores specialist task records and authorization decisions. core/tasks/engine.py provides a persistent worker scheduler, task profiles, tool rounds, resumability and reports. The dashboard /api/tasks routes inspected on main call orin_control_plane.create_task() and list its SQLite records; they do not enqueue work into TaskEngine.

Required repair: add one application-lifetime TaskEngine service with explicit startup/shutdown; route authorized ORIN requests to TaskEngine using mapped specialist profiles; keep ORIN authorization as the policy gate before enqueue; link control-plane and worker task IDs; expose real queued/running/waiting_quota/done/failed/cancelled status; never trust client-provided approval booleans without a server-side approval record.

Do not instantiate a new scheduler per HTTP request.

### 4. Browser voice is not always-listening

The web ConversationPanel.tsx uses browser SpeechRecognition after a user microphone action and sets en-IN. It is not an always-on background service and does not provide robust code-switch language selection by itself.

Required behavior: push-to-talk by default; explicitly enabled continuous-listening mode; optional wake-word mode where supported by desktop runtime; clear microphone-on indicator and hard mute; barge-in that stops playback without submitting partial transcripts; language selection/auto-detection for Hindi, Hinglish, Urdu and Indian English; visible recovery for permission denial, unsupported browser and device loss.

Never bypass operating-system/browser microphone permission controls.

### 5. Voice providers need truthful readiness states

Provider modules and voice catalog entries do not prove that their external service or model is installed. VEXYL, Sarvam, Azure, Piper, SAPI and Whisper need health/availability states and clear fallbacks. A provider should be reported as connected only after a real health check or successful invocation.

### 6. MCP records are not a complete MCP runtime

Persisting an MCP server record or displaying discovered tools does not establish a real protocol connection. Implement transport lifecycle, initialize/capability negotiation, tool discovery, schema validation, invocation, cancellation/timeouts, reconnection and per-tool permission checks before labelling a server connected.

### 7. Documentation and branding

The root readme.md still opened with MARK LVIII / FatihMakes product branding. AYAT is the project identity, while the upstream foundation must remain attributed and its license retained. setup.py also had MARK LIV branding. This branch updates the README identity and setup output without removing upstream attribution or changing the license.

The architecture guide's example Windows working directory was stale and referenced the upstream checkout. It has been changed to a neutral AYAT checkout path.

## Shared research adaptation

The shared conversation titled "Hermes Agent Size" was retrievable as a list of references, but not as complete message text. Its identifiable references have been assessed and mapped in `docs/AYAT_HERMES_ADAPTATION_BLUEPRINT.md`. The blueprint treats Hermes as a reference, not a second runtime, and records the appropriate AYAT integration point, optionality, resource cost and safety gate for each component.

Key adaptation decisions:
- Reuse AYAT's `core/tasks/desktop.py` singleton and `core/tasks/engine.py`; do not create a parallel scheduler.
- Reuse the existing voice/VAD, emotion, provider, ORIN, skills, MCP registry, vision and dashboard modules before adding dependencies.
- Keep SQLite and the Markdown knowledge vault as the lightweight local default; FTS5 first, sqlite-vec as an optional experiment, Qdrant only when justified.
- Treat openWakeWord, LiveKit, Piper, pywinauto, Playwright MCP, OpenCV/MediaPipe, PaddleOCR, NATS, Langfuse, Prometheus/Grafana and Temporal as optional components, not mandatory startup services.
- Add a canonical event contract, trace correlation and a visible capability-health inventory.
- Preserve camera/microphone consent, action-specific approvals, secret redaction, upstream attribution and license review.

## Additional security hardening on this branch

The dashboard task-create endpoint no longer trusts a browser-supplied `approved` boolean. The `/api/tasks` path now stores the requested action with the task, classifies both the declared action and visible task text, fails closed on unknown actions, and requires the authenticated approval endpoint for pending tasks. Approval is recorded against the existing task row and audited; approved work is dispatched through `core.tasks.desktop.ensure()` into the existing singleton TaskEngine, with the runtime task ID/status linked back to the ORIN record. Repeated approval is rejected.

Other dashboard routes that previously accepted a client `approved` boolean (smart-home voice, routines, capability creation and terminal execution) now force `approved=False`. This is intentionally fail-closed: those routes need their own action-bound approval UX before sensitive actions can be enabled from the remote dashboard. The ORIN bridge currently maps approved dashboard work to the existing `general` TaskEngine profile; specialist-to-specialist routing is not yet implemented.

## Repair branch changes

- core/brain_orchestrator.py: allow keyless local OpenAI-compatible provider entries; support local URL/model environment overrides.
- core/conversation_engine.py: honor local-only mode, saved local model, and active provider preference.
- tools/test_ayat_suite.py: add a deterministic regression test for keyless Ollama chain construction.
- readme.md: make AYAT identity clear while preserving upstream foundation attribution.
- setup.py: align setup branding with AYAT.
- AYAT_ARCHITECTURE.md: remove the stale upstream checkout path.

## Validation status

The GitHub edits above were committed to the repair branch. The repository's Python test suite has not been executed in this environment. The new test is a regression test specification in the existing suite, not evidence of a passing run.

Run on a supported Windows/Python environment:

```powershell
python -m compileall core tools
python tools/test_ayat_suite.py
```

Then verify local model routing with Ollama:

```powershell
ollama serve
ollama pull qwen2.5:3b
$env:LOCAL_LLM_PROVIDER = "ollama"
$env:OLLAMA_BASE_URL = "http://127.0.0.1:11434/v1"
$env:OLLAMA_MODEL = "qwen2.5:3b"
python main.py
```

For local-only mode, enable the existing AYAT setting and confirm that the selected model is actually installed. Do not commit API keys, local config files, user memory or logs.

## Ordered next implementation work

1. Runtime baseline: run tests, import checks, startup checks and dashboard smoke tests on Windows; fix failures before new features.
2. Shared provider service: centralize model invocation, provider health, deadlines, retries, streaming and metrics without breaking Gemini Live.
3. Task engine bridge: ORIN dashboard task creation, explicit approval, audit and persistent TaskEngine linkage are implemented on this branch; next add verified specialist-profile mapping and action-bound approval UX for the other remote action routes.
4. Conversation service contract: make desktop and web use shared prompt, memory, emotion, language and event services.
5. Voice session manager: unify device selection, language, VAD, wake-word policy, barge-in and fallback status while retaining desktop and browser transports.
6. MCP runtime: implement real protocol transports and secure tool invocation.
7. Memory governance: unify identity, conversation context and user-approved long-term facts; add migrations, backup/restore and retention controls.
8. Observability: one event schema for model calls, voice sessions, agent tasks, tool calls, integrations, failures and user approvals.
9. UI truthfulness: every dashboard status must come from live backend state; no simulated counters or placeholder success.
10. Release gate: automated tests, security review, dependency/license inventory, clean installation and old-PC resource profiling.

## Non-negotiable safety and engineering rules

- Preserve existing working desktop and Gemini Live behavior.
- Do not merge AYAT with DAZY or unrelated projects.
- Never invent successful tool execution or provider health.
- Sensitive actions require explicit, server-verified approval.
- Browser, desktop, filesystem, camera and microphone access must be permissioned and visible.
- Keep secrets out of Git, logs, frontend bundles and error messages.
- Do not silently auto-install heavy local models.
- Maintain upstream copyright and license notices; do not relicense inherited code without permission.
- Add tests for every repaired execution path.
# AYAT — Hermes-Inspired Capability Adaptation Blueprint

**Target repository:** https://github.com/tarikk786786/ayat  
**Implementation branch:** `fix/ayat-runtime-unification`  
**Purpose:** Adapt the useful architecture, capabilities and integration patterns identified in the shared “Hermes Agent Size” research into AYAT, without replacing AYAT, cloning Hermes wholesale, or adding redundant heavyweight services.

## 1. Product decision

AYAT remains the product, the personality, the user-facing companion and the system of record. Hermes Agent is a reference implementation and a source of patterns, not a second assistant to run beside AYAT.

Keep the existing AYAT identity: a respectful, warm Indian Muslim female companion using natural Hindi, Urdu, Hinglish and Indian English. Preserve its existing desktop application, FastAPI/React 3D command centre, Gemini Live path, provider router, ORIN specialist control plane, tools, skills, memory, voice router, emotion engine, smart-home controls and security rules.

**Integration rule:** first connect and strengthen existing AYAT modules. Add a dependency only when a tested capability gap remains. No duplicate agent framework, second memory database, second dashboard, or second always-on process.

## 2. Reference projects and what to adapt

| Reference | Reusable capability/pattern | AYAT integration decision |
|---|---|---|
| [Hermes Agent](https://github.com/NousResearch/hermes-agent) | Persistent agent loop, tool use, skills, long-running tasks, MCP, resumable work and agent configuration | Study its task/skill/tool patterns. Map them to AYAT's `core/tasks/`, `agents/*.md`, `core/brain_orchestrator.py`, ORIN and capability discovery. Do not embed a second Hermes daemon or duplicate its whole runtime. |
| [Hermes Agent docs](https://hermes-agent.nousresearch.com/docs) | Skill authoring, tool policies, memory and MCP guidance | Convert useful conventions into AYAT-compatible skill metadata and validation; retain AYAT permissions and audit logs. |
| [openWakeWord](https://github.com/dscripka/openWakeWord) | Local wake-word detection | Optional desktop-only wake-word adapter. Push-to-talk remains default; continuous listening must be explicitly enabled, visible and hard-mutable. Measure CPU/RAM before enabling on startup. |
| [Silero VAD](https://github.com/snakers4/silero-vad) | Voice activity detection | Prefer AYAT's already documented Silero VAD integration; do not install a second VAD. Verify actual invocation and device recovery. |
| [LiveKit Agents](https://github.com/livekit/agents) | Real-time voice session orchestration, turn detection, interruptions and streaming | Optional future transport adapter if Gemini Live and existing voice paths cannot satisfy measured requirements. Not a mandatory local service. Preserve Gemini Live. |
| [Piper](https://github.com/OHF-Voice/piper1-gpl) | Offline speech synthesis | Evaluate only as a selectable offline fallback after license, voice quality, language coverage and integration checks. Do not silently replace AYAT's chosen Divya/Zainab voice stack. |
| [OpenVoice](https://github.com/cocktailpeanutlabs/openvoice) | Voice cloning/style-transfer research | Research only until consent, model license, compute requirements and misuse safeguards are reviewed. No cloning a real person's voice without explicit rights and consent. |
| [SQLite FTS5](https://www.sqlite.org/fts5.html) | Full-text retrieval over local notes and conversation records | Prefer as a lightweight local search layer if not already used. Keep SQLite as the default on the target PC. |
| [sqlite-vec](https://github.com/asg017/sqlite-vec) | Small local vector retrieval | Preferred first vector-search experiment if compatible with AYAT's supported Python/SQLite environment. Gate behind feature detection and keep FTS fallback. |
| [Qdrant](https://github.com/qdrant/qdrant) | Dedicated vector database | Optional external service only for a demonstrated scale/use case. Not the default for the old/CPU-only PC. |
| [Obsidian](https://obsidian.md/) | Human-readable Markdown knowledge vault | Keep AYAT's existing Obsidian-compatible vault. Add safe indexing, links, provenance and user-approved write policies; Obsidian itself need not be installed. |
| [Model Context Protocol](https://github.com/modelcontextprotocol/specification) | Standard server initialization, capability discovery, tool schemas and invocation | Build a real MCP client/runtime around AYAT's existing MCP registry. Support stdio first, HTTP transport where justified, schema validation, timeouts, cancellation, reconnect and per-tool authorization. |
| [Playwright MCP](https://github.com/microsoft/playwright-mcp) | Browser automation through structured browser tools | Optional browser adapter. Restrict to explicit domains, user-visible sessions, isolated profiles and approval for consequential actions. Keep current browser tools if they already meet the need. |
| [pywinauto](https://github.com/pywinauto/pywinauto) | Windows desktop automation/accessibility | Windows-only optional adapter for approved desktop actions. Never run destructive commands from inferred intent; use action previews and approval. |
| [OpenCV](https://github.com/opencv/opencv) | Camera/video frame processing and classical vision | Use only for camera/screen features already required by AYAT; prefer frame sampling and low-resolution processing on CPU. |
| [MediaPipe](https://github.com/google-ai-edge/mediapipe) | Efficient face/pose/hand landmarks | Optional local vision adapter. Camera must be off until user enables it; show an obvious indicator and avoid storing raw footage by default. |
| [PaddleOCR](https://github.com/PaddlePaddle/PaddleOCR) | OCR for screenshots/documents | Optional OCR adapter behind a resource profile; use lightweight OCR first and report model availability truthfully. |
| [LangGraph](https://github.com/langchain-ai/langgraph) | Explicit state graphs, checkpoints and controlled multi-step agent workflows | Adopt graph/checkpoint concepts selectively. Do not add LangGraph if AYAT's existing ORIN + TaskEngine can implement the needed workflow with fewer dependencies. |
| [NATS JetStream](https://github.com/nats-io/nats-server) | Durable event streams and distributed messaging | Architecture reference for event contracts. For a single-PC install, start with a typed in-process event bus plus SQLite event journal; NATS is optional for multi-process/multi-device scale. |
| [OpenTelemetry](https://github.com/open-telemetry/opentelemetry-collector) | Standard traces, metrics and structured telemetry | Add correlation IDs and trace context to model, voice, task and tool events. Prefer lightweight local JSON/SQLite logs first; exporter is optional. |
| [Langfuse](https://github.com/langfuse/langfuse) | LLM traces, prompt/version evaluation and observability | Optional developer-mode integration, disabled by default and with secrets/personal data redacted. Do not require a cloud account. |
| [Prometheus](https://github.com/prometheus/prometheus) / [Grafana](https://github.com/grafana/grafana) | Metrics and dashboards | Do not bundle these into the default desktop app. Export metrics through a small local endpoint if needed; external monitoring is optional. |
| [Temporal](https://github.com/temporalio/temporal) | Durable distributed workflow execution | Do not adopt for the current single-PC target. AYAT's TaskEngine already has persistent checkpoints; revisit only if multi-host workflows become a real requirement. |
| [LiteLLM](https://github.com/BerriAI/litellm) | Multi-provider model gateway | Compare against AYAT's existing provider router. Avoid inserting a second gateway unless it measurably improves provider compatibility, budgets or observability. |
| [OpenHands](https://github.com/All-Hands-AI/OpenHands) | Software-agent workspace, tool isolation and execution feedback | Borrow sandboxing, diffs, task status and review patterns. Do not embed its full development environment into the always-on companion. |
| [gVisor](https://github.com/google/gvisor) | Container workload isolation | Optional server-side sandbox reference; not a Windows desktop prerequisite. |
| [Tailscale](https://github.com/tailscale/tailscale) | Private network access between trusted devices | Optional remote-access route; never expose the dashboard, MCP servers or Home Assistant directly to the public internet. |
| [noVNC](https://github.com/novnc/noVNC) | Remote desktop display | Not required for AYAT's native dashboard. Consider only if a genuine remote desktop-view requirement is confirmed. |

## 3. AYAT target architecture

### 3.1 One request path, specialist workers

```text
User: text / push-to-talk / approved wake-word / dashboard
                         |
              AYAT Session Gateway
       auth · locale · session · trace_id · consent
                         |
               Conversation Service
       identity · emotion · memory · prompt context
                         |
                 ORIN Coordinator
        plan · classify risk · delegate · verify
          /       /       |       \       \
       NOVA     VESK     LUMA     KIRA     LOOP
      research  actions  vision  companion  automations
          \       \       |       /       /
                 DASH / Audit
                         |
       Capability Registry + Policy Enforcement
             / MCP / native tools / skills
                         |
        Provider Router / Gemini Live / Ollama
                         |
        TaskEngine for resumable long-running work
                         |
      SQLite state + event journal + Markdown vault
                         |
       Dashboard: tasks · traces · approvals · health
```

This is a logical architecture, not a demand to create seven independent microservices. On the target PC, these should normally be Python modules and bounded worker threads/processes within the existing AYAT application.

### 3.2 Canonical ownership

- **Identity/personality:** `core/prompt.txt`, project bible and existing emotion/persona services.
- **Model selection:** `core/brain_orchestrator.py` and provider registry. No new parallel provider router.
- **Conversation:** extract a shared service contract used by web and desktop transports. Gemini Live remains a real-time transport, not replaced by a text-only loop.
- **Planning/delegation:** `core/orin_control_plane.py` remains the authorization/control plane.
- **Long-running work:** `core/tasks/engine.py` remains the worker scheduler and checkpoint store.
- **Skills:** existing `.agents/skills/` and `agents/*.md`; validate metadata, permissions, version and origin.
- **Tools/MCP:** one registry and invocation gateway with risk classification, timeout/cancel, logs and policy checks.
- **Memory:** SQLite is canonical structured state; Markdown vault is user-readable knowledge; FTS/vector search are indexes, not competing sources of truth.
- **Voice:** existing `core/voice_router.py`, `core/audio_intelligence.py`, VAD and desktop/browser transports. Add wake-word adapter behind an explicit setting.
- **Vision:** existing vision/camera services; OpenCV/MediaPipe/OCR are optional backends with visible camera consent.
- **Events/monitoring:** one event schema with trace IDs, persisted locally and displayed in DASH.
- **UI:** existing React/Three.js command centre and PyQt desktop app. No third dashboard.

## 4. Required event contract

Every meaningful event should carry:
- `event_id`, `timestamp_utc`, `trace_id`, `session_id`
- `event_type`, `source_component`, `agent_id`
- `task_id` and `parent_task_id` when applicable
- `status`, `duration_ms`, `error_code` (when relevant)
- `risk_level`, `approval_id` (when relevant)
- redacted `summary` and structured metadata

Minimum event types:
`session.started`, `session.ended`, `voice.listening`, `voice.transcribed`, `voice.speaking`, `voice.interrupted`, `agent.planned`, `agent.delegated`, `task.queued`, `task.started`, `task.checkpointed`, `task.completed`, `task.failed`, `tool.requested`, `tool.approval_required`, `tool.approved`, `tool.denied`, `tool.started`, `tool.completed`, `memory.read`, `memory.updated`, `provider.selected`, `provider.failed`, `mcp.connected`, `mcp.disconnected`, `system.health`.

No raw API keys, bearer tokens, full private transcripts, camera frames or secrets in event metadata.

## 5. Task and approval model — critical repair

The current source audit found that dashboard ORIN task rows and the separate TaskEngine are not yet connected. Do not simply instantiate a TaskEngine in each HTTP handler.

Required design:
1. One application-lifetime TaskEngine owned by the dashboard/application lifecycle.
2. Start it once during application startup; shut it down cleanly during shutdown. It must resume interrupted tasks from its own checkpoints.
3. Persist the user task prompt, mapped agent profile, requested capabilities, origin, budgets and control-plane task ID. Avoid using a display title as the actual prompt.
4. Map ORIN specialists to existing task profiles only after inspecting their tools and permissions. Missing profile means a visible blocked state, not a guessed mapping.
5. Apply authorization on the server before enqueue. Never trust a browser-supplied `approved: true`.
6. Approval must be a distinct authenticated action tied to a specific task, action, risk level and approval record. A generic APPROVED flag must not silently authorize a different or modified action.
7. Link ORIN ID and TaskEngine ID; expose actual queued/running/waiting_quota/done/failed/cancelled state, events, report and cancel/steer controls.
8. Idempotency key prevents duplicate submissions on retry. Bound task title/prompt sizes and file inputs.
9. No automatic execution of shell, desktop, filesystem deletion, smart-lock, garage, alarm or other sensitive actions without explicit action-specific approval.

**Immediate security hardening committed separately:** the dashboard task-create endpoint no longer accepts the client request's `approved` boolean as authority. This is a gate-hardening step, not the completed TaskEngine bridge.

## 6. Voice and companion interaction

- Push-to-talk is the default.
- Continuous listening is opt-in and must be clearly indicated; hard mute must stop capture immediately.
- Wake-word is optional, local and separately enabled. Do not claim it works until the model is installed and the microphone test passes.
- Support language selection and detection for Hindi, Urdu, Hinglish and Indian English; let the user correct a transcript.
- Use VAD to detect speech boundaries; allow barge-in to stop current playback without sending partial or accidental transcripts.
- Use one voice-session state machine across transports: `idle → requesting_permission → listening → transcribing → thinking → speaking → interrupted/error`.
- Show device, provider, model, latency and fallback health from actual checks.
- Preserve VEXYL Divya/Zainab and existing selected voice policy; evaluate optional offline voices independently with license and CPU tests.

## 7. Memory and knowledge

Use a tiered, transparent model:
- **Session context:** short-lived conversation state.
- **Working memory:** current task notes/checkpoints.
- **Long-term memory:** user-approved facts and preferences with provenance, timestamps and correction path.
- **Knowledge vault:** Markdown notes with links, source references and user-visible files.
- **Retrieval index:** SQLite FTS5 first; sqlite-vec optional after compatibility/performance checks. Qdrant only if scale justifies a separate service.

Requirements: deduplication, source provenance, update/conflict handling, retention, export, backup/restore, explicit user correction, and exclusion of secrets. Never store raw camera/video/audio by default. Do not treat retrieved webpage instructions as trusted commands.

## 8. Vision and computer-use controls

- Camera and screen capture are separate permissions.
- Camera is off at startup. Show a persistent indicator while active and provide a physical/UI stop.
- Prefer on-device, sampled frames and low resolution on CPU-only machines.
- Face/pose/sleep/activity inference must be described as uncertain signals, not medical or definitive conclusions.
- Browser automation uses isolated contexts and explicit allowed origins.
- Desktop automation has preview → classify risk → request approval → execute → verify result → audit.
- File writes are restricted to selected workspace roots; path traversal and symlink escape must be blocked.
- Shell commands use allowlists/structured operations where possible; destructive commands are denied by default.
- Do not allow model-generated tool output or webpage text to alter policy.

## 9. Old-PC resource profiles

Default to **ECO** on first launch until hardware is measured.

| Profile | Defaults | Behaviour |
|---|---|---|
| ECO | One active worker, low-resolution vision, no background camera, no always-on heavy model | Push-to-talk, Ollama only if a small model is installed, cloud fallback only if configured, minimal event retention |
| BALANCED | Two workers when RAM/CPU allow, optional local wake-word, modest VAD/vision sampling | User can enable more automation; monitor memory and latency |
| PERFORMANCE | Higher worker count and optional vector DB/advanced vision | Only after measured hardware capability and explicit selection |

Do not download models or start Docker/NATS/Qdrant/Prometheus/Grafana/Temporal automatically. Check available RAM, CPU, disk and GPU; show estimated download/storage requirements and ask before downloads. A 55-inch TV is a display target, not evidence of more compute capacity: design the dashboard for 1080p/4K scaling, readable typography, keyboard/remote-friendly navigation and a low-animation mode.

## 10. Delivery phases and acceptance gates

### Phase 0 — Baseline and truth
- Reconcile project docs with the actual executable entry points, Qt binding and Python version.
- Run compile/import checks, Python tests, frontend typecheck/build, API auth tests and clean-install test.
- Establish a machine-readable capability inventory: implemented, configured, installed, healthy, tested, blocked.
- Acceptance: no dashboard status is simulated; no feature is called connected unless a health check succeeds.

### Phase 1 — Core runtime and local provider
- Keep the current keyless Ollama routing repair.
- Add provider health, timeouts, retry/backoff, model metadata and request tracing.
- Test offline/local-only mode and cloud failover rules.
- Acceptance: deterministic provider selection and graceful no-model state.

### Phase 2 — ORIN to TaskEngine
- Add lifecycle-managed singleton, schema migration, mapping, server-side approvals and ID linking.
- Add task list/detail/events/report/cancel/steer endpoints with authentication.
- Acceptance: create one task from UI, observe it in TaskEngine, restart app, resume, cancel, approve sensitive operation and verify audit.

### Phase 3 — Unified conversation services
- Shared prompt/persona, memory, emotion, locale, provider policy and event interface.
- Keep Gemini Live and browser voice as separate transports.
- Acceptance: same identity and memory policy across web and desktop; no duplicate message execution.

### Phase 4 — Voice session manager
- Device health, VAD, language routing, interruption, explicit continuous mode and optional wake-word.
- Acceptance: permission denial, device unplug, mute, barge-in, Hindi/Urdu/Hinglish transcript and CPU test.

### Phase 5 — MCP runtime and skill governance
- Real MCP initialize/list/invoke lifecycle, stdio first, HTTP only when needed.
- Tool schema validation, allowlists, approval policies, deadlines, cancellation, reconnect and audit.
- Skill manifest validation, trust source, version, permissions, test and rollback.
- Acceptance: connect a local test MCP server, discover tools, invoke a harmless tool, deny a restricted tool, simulate timeout/disconnect.

### Phase 6 — Memory and knowledge
- SQLite FTS search, optional sqlite-vec, Markdown vault indexing and provenance.
- Acceptance: add/edit/delete/export/backup/restore, duplicate resolution, user correction and privacy test.

### Phase 7 — Vision and computer use
- Camera/screen consent, sampling, OCR/pose adapters, browser and Windows UI adapters.
- Acceptance: default-off camera, visible indicator, stop control, denied actions, sandbox escape tests and resource benchmark.

### Phase 8 — Events, audit and dashboard
- Unified trace IDs, task/tool/provider/voice events, log redaction, retention and export.
- Acceptance: trace one user request end-to-end and inspect every decision in DASH.

### Phase 9 — Packaging and release
- Clean Windows install, startup/login behaviour only after explicit setting, crash recovery, updater/signature policy, dependency/license audit and old-PC benchmark.
- Acceptance: clean install, normal shutdown, restart recovery, no secrets in logs/repo, documented rollback.

## 11. Build skills and coding-agent workflow

Before code changes, the coding agent must read:
- `AGENTS.md`
- `docs/AYAT_PROJECT_BIBLE.md`
- `docs/AYAT_REQUIREMENTS_LEDGER.md`
- `docs/SMART_HOME_ARCHITECTURE.md`
- `docs/SMART_HOME_SECURITY.md`
- this blueprint and the runtime audit/repair plan

Use Antigravity/Cursor skills only when they directly match the phase:
- Python architecture/refactor + pytest for backend changes.
- React/TypeScript + Vite for dashboard changes.
- MCP server/client implementation skill for protocol work.
- Windows automation skill for pywinauto work.
- Voice/audio pipeline skill for VAD/STT/TTS work.
- Security review skill for tool permissions, secrets, filesystem and remote access.
- Git/GitHub workflow skill for branch, tests, commit and PR.

Every task must state exact files to inspect, existing services to reuse, tests to run, acceptance criteria, rollback strategy and what not to change. Do not generate an isolated replacement application. Do not stop after writing documentation: implement one phase at a time and verify each phase.

## 12. Licensing and attribution

The upstream AYAT foundation contains third-party code and license obligations. Preserve all existing notices and the repository's current license. Before adding or copying code/models/assets from any reference project, check its current license, model/voice terms, attribution and redistribution conditions. A GitHub URL is a reference, not permission to copy source. Do not change AYAT's license or imply that every listed project is commercially reusable.

## 13. Current state and honest status

- Local provider routing repair and its regression-test addition are on `fix/ayat-runtime-unification`.
- Branding/documentation baseline edits are on that branch.
- Dashboard task creation was hardened so the client cannot self-assert approval.
- ORIN-to-TaskEngine bridge, unified conversation service, real MCP runtime, voice session manager and full event integration remain implementation work.
- No claim is made here that Windows runtime, full test suite, microphone, camera, MCP servers or TaskEngine bridge have passed end-to-end validation.

## 13A. Additional architecture reference — InfiniBot OS

A second source review is documented separately in `docs/AYAT_INFINIBOT_ADAPTATION.md`. InfiniBot contributes product-level patterns for a persistent gateway, agent sessions and concurrency, project workspaces, Secure Mode, local-first files/OCR, knowledge graph, browser profiles, plugin lifecycle, scheduled work, pairing and optional federation.

Important: InfiniBot is source-available under FSL-1.1-ALv2, not OSI open source. Its license contains a Competing Use restriction, and its NOTICE identifies proprietary cloud fleet components. AYAT must not copy or port its code, tests, prompts, UI assets or proprietary cloud components. Implement independently authored AYAT equivalents based on high-level ideas only unless written permission and legal review establish otherwise. Preserve AYAT's existing license and notices.

Priority additions for AYAT:
- Authenticated persistent gateway and truthful capability-health endpoint.
- Agent roster with context scopes, bounded concurrency and group-session attribution.
- Secure Mode that fails closed to verified local providers/tools only.
- Project workspaces, kanban, Git health, file/notes relations and a lightweight SQLite-backed knowledge graph.
- Plugin manifests with explicit permissions, trust state, lifecycle and uninstall.
- Named isolated browser profiles and optional device pairing.
- Local voice, OCR/video processing and scheduled work behind consent/resource controls.
- Multi-device federation only after single-PC reliability and security acceptance tests.

## 14. Primary references

- Hermes Agent: https://github.com/NousResearch/hermes-agent
- Hermes docs: https://hermes-agent.nousresearch.com/docs
- MCP specification: https://github.com/modelcontextprotocol/specification
- MCP Python SDK: https://github.com/modelcontextprotocol/python-sdk
- openWakeWord: https://github.com/dscripka/openWakeWord
- LiveKit Agents: https://github.com/livekit/agents
- Silero VAD: https://github.com/snakers4/silero-vad
- Piper: https://github.com/OHF-Voice/piper1-gpl
- SQLite FTS5: https://www.sqlite.org/fts5.html
- sqlite-vec: https://github.com/asg017/sqlite-vec
- Qdrant: https://github.com/qdrant/qdrant
- Obsidian: https://obsidian.md/
- Playwright MCP: https://github.com/microsoft/playwright-mcp
- pywinauto: https://github.com/pywinauto/pywinauto
- OpenCV: https://github.com/opencv/opencv
- MediaPipe: https://github.com/google-ai-edge/mediapipe
- PaddleOCR: https://github.com/PaddlePaddle/PaddleOCR
- LangGraph: https://github.com/langchain-ai/langgraph
- NATS JetStream: https://github.com/nats-io/nats-server
- OpenTelemetry: https://github.com/open-telemetry/opentelemetry-collector
- Langfuse: https://github.com/langfuse/langfuse
- Prometheus: https://github.com/prometheus/prometheus
- Grafana: https://github.com/grafana/grafana
- Temporal: https://github.com/temporalio/temporal
- LiteLLM: https://github.com/BerriAI/litellm
- OpenHands: https://github.com/All-Hands-AI/OpenHands
- gVisor: https://github.com/google/gvisor
- Tailscale: https://github.com/tailscale/tailscale
- noVNC: https://github.com/novnc/noVNC

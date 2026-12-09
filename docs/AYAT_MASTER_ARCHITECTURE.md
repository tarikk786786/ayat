# AYAT — Master Architecture

**Product:** AYAT — Personal AI Companion & Desktop Operating Environment  
**Creator:** Tarik Islam  
**Upstream foundation:** Mark LVIII (attribution + LICENSE retained)  
**Baseline preserved:** `main` @ `3c52bfa`

## 1. Design principles

1. **One product, many surfaces** — desktop Live, web OS, phone/LAN API share one control plane.
2. **ORIN is the authority** — intent, risk, model choice, agent/tool selection, approvals, verification, audit.
3. **Reuse before replace** — `brain_orchestrator`, `TaskEngine`, providers, actions, emotion/voice stay.
4. **Honest status** — READY/CONNECTED/COMPLETED only after verified runtime behavior.
5. **Lightweight default** — SQLite + JSON; optional services off at boot; CPU-only baseline.
6. **Fail closed** — never trust model- or client-supplied approval flags.
7. **Backward compatible** — additive migrations; keep existing APIs working while deepening them.

## 2. Target control plane

```
                 ┌─────────────────────────────────────────┐
  Surfaces       │  Desktop Live │ Web OS │ Phone/WS/API   │
                 └───────────────┬─────────────────────────┘
                                 │
                                 ▼
                 ┌─────────────────────────────────────────┐
                 │              ORIN                       │
                 │  intent · risk · context · plan         │
                 │  model select · agent/tool · approve    │
                 │  verify · memory write · audit          │
                 └───────┬───────────┬───────────┬─────────┘
         ┌───────────────┼───────────┼───────────┼──────────────┐
         ▼               ▼           ▼           ▼              ▼
   Model Gateway   Specialist   Tool/Skill   Memory        Event Bus
   (brain +        Agents       / MCP /      domains       + traces
    optional       (profiles)   Actions
    LiteLLM)
         │               │           │
         └───────────────┴───────────┴──► TaskEngine (durable work)
```

### ORIN façade (Phase C)

New module (proposed): `core/orin/orchestrate.py` (or elevate `orin_control_plane.py`) exposing:

```text
submit(request) -> ExecutionRecord
approve(execution_id, user) -> ExecutionRecord
cancel(execution_id) -> ExecutionRecord
status(execution_id) -> ExecutionRecord
```

Internally calls existing `BrainOrchestrator`, `TaskEngine.ensure()`, permission policy, `event_bus.publish`.

LangGraph: **optional later**; not required if this façade + TaskEngine meet needs.

## 3. Shared execution contract

Every non-trivial request persists an `ExecutionRecord`:

| Field | Purpose |
|---|---|
| `execution_id` / `task_id` | Stable ID |
| `parent_id` | Subtasks |
| `session_id` / `user_id` | Tenancy |
| `intent` / `task_type` | Classification |
| `context_refs` | Memory / file / conversation refs |
| `model` / `provider` | Selected + fallbacks tried |
| `agent_id` | ORIN / NOVA / … |
| `tools` | Planned + invoked |
| `permission` | Decision + approval ref |
| `steps[]` | Plan / tool / verify |
| `status` | queued/running/waiting_approval/done/failed/cancelled |
| `started_at` / `completed_at` | Timestamps |
| `result` / `verification` | Outcomes |
| `error` / `retries` | Failure data |
| `audit[]` | Append-only events |

Storage: extend ORIN SQLite + link `runtime_task_id` to TaskEngine files (as drafted in PR #1).

## 4. Surface responsibilities

| Surface | Keep | Must call ORIN for |
|---|---|---|
| Desktop Gemini Live | Realtime audio/tools | Sensitive tools, background jobs, memory writes policy |
| Web `/api/chat` | Fast companion turns | Same permission + memory + audit contract |
| `/api/tasks` | UI | Create/approve/dispatch via ORIN→TaskEngine |
| Voice STT/TTS | Adapters | Transcripts enter chat through same chat/ORIN path |
| MCP / skills | Registries | Invoke only through permissioned tool layer |

## 5. Specialist agents (logical)

| ID | Responsibility | Backing |
|---|---|---|
| ORIN | Coordination | Façade |
| NOVA | Deep reasoning/planning | Strong model + research tools |
| VESK | Browser/OS/tools | actions + Playwright |
| LUMA | Memory/knowledge | memory_manager + vault (+ optional vectors later) |
| KIRA | Research/docs | web_search + retrieval |
| DASH | Health/audit | backend_intelligence + event_bus |
| LOOP | Schedules/automations | TaskEngine + routines (real execute) |

Names in code today differ slightly from the product brief (e.g. LUMA=Vision in current ORIN file). **Normalize in Phase E** with a compatibility alias map; do not break API strings abruptly.

## 6. Model intelligence

Phase Two evaluates **LiteLLM** as optional gateway in front of OpenAI-compatible providers. Until then:

- Keep `PROVIDER_REGISTRY` + `build_provider_chain`
- Fix keyless local providers
- Add capability tags (tools/vision/audio/structured) on registry entries
- Route by task_type + resource profile (ECO/BALANCED/HIGH)

## 7. Memory domains (target)

| Domain | Baseline store | Evolution |
|---|---|---|
| Working | SQLite messages | Keep |
| Episodic | system_events + task results | Structured schema |
| Personal | `long_term.json` | Keep; add provenance/confidence |
| Project | projects category + vault | Keep |
| Semantic | optional later | One engine only if needed |
| Procedural | skills + successful workflows | Link to skill registry |

**Primary architecture decision:** SQLite + JSON + Markdown vault as source of truth. Evaluate Mem0/Letta/Graphiti/Qdrant only after a measured retrieval failure; pick **one** add-on max.

## 8. Capability & MCP

Lifecycle states must be earned:

`DISCOVERED → VERIFIED → ANALYZED → APPROVAL_REQUIRED → INSTALLING → INSTALLED → HEALTH_CHECKED → ENABLED`

MCP: official Python SDK client manager; status `CONNECTED` only after initialize + health.

## 9. Security model (summary)

Risk levels LOW/MEDIUM/HIGH/CRITICAL with explicit approval store. See `AYAT_SECURITY_MODEL.md`.

## 10. Resource profiles

| Profile | Behavior |
|---|---|
| LOW_RESOURCE / ECO | tiny/base STT, no auto model pull, max_parallel=1 |
| BALANCED | current defaults |
| HIGH_PERFORMANCE | optional larger models when user enables |

App must start with optional integrations disabled.

## 11. Diagram — request happy path

```
User → Surface → Auth → ORIN.submit
  → classify intent/risk
  → retrieve context (memory domains)
  → select model (gateway)
  → plan steps
  → if sensitive: WAITING_APPROVAL (UI Approval Center)
  → delegate agent / tools
  → TaskEngine or inline tool
  → verify result
  → respond + TTS optional
  → episodic/personal memory update (policy)
  → event_bus + observability
```

## 12. Migration stance

- Prefer adapting PR #1 / PR #2
- Additive DB columns/tables via `core/migrations.py`
- Deprecate false READY labels in the same release that adds health checks
- No force-push; feature branch → PR into `main`

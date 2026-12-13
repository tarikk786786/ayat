# 02 — Reference architecture patterns

Use this as a decision aid. Select only the layers the project needs. A small app may be a modular monolith; a distributed product may split selected services after measuring real requirements.

```mermaid
flowchart TB
  U[Users / Devices / External Events] --> UI[Web / Desktop / Mobile UI]
  UI --> EDGE[API Gateway / Auth / Rate Limits]
  EDGE --> APP[Application Services / Domain Logic]
  APP --> ORCH[Task Orchestrator - one owner]
  ORCH --> AGENTS[Agent Runtime / Specialist Workers]
  ORCH --> ROUTER[Provider-Neutral Model Router]
  AGENTS --> CAP[Capability Registry / MCP / Plugins / APIs]
  CAP --> EXT[Browser / Files / GitHub / Devices / SaaS]
  APP <--> DATA[(Domain DB / Memory / Search / Object Storage)]
  ORCH <--> WF[Workflow / Scheduler / Event Bus]
  WF --> WORKERS[Background Workers]
  APP --> POLICY[Policy / Approval / Secrets / Audit]
  ORCH --> OBS[Logs / Metrics / Traces / Evaluations]
  CAP --> POLICY
  AGENTS --> OBS
  UI <-->|SSE / WebSocket| EVENTS[Live Event Gateway]
  WF --> EVENTS
```

## Layer responsibilities

| Layer | Responsibility | Design constraint |
|---|---|---|
| Presentation | user journeys, UI state, accessibility | never fabricate backend state |
| API/edge | authentication, contracts, rate limits | version public contracts |
| Domain services | product-specific business logic | keep business rules outside prompts |
| Orchestrator | task state, planning, delegation | exactly one primary owner per workflow |
| Agent runtime | run role-specific instructions and tool loops | limited tool scope and budgets |
| Model router | provider/model selection and fallback | provider-neutral, configurable |
| Capability gateway | tools, MCP, APIs, plugins and skills | schema + permission + provenance |
| Workflow/event | schedules, durable tasks, events | add broker/durable engine only when needed |
| Data/memory | canonical data, retrieval, artefacts | define source of truth and retention |
| Policy/security | allow/deny/approval decisions | model cannot authorize itself |
| Observability | logs, traces, metrics, evaluation | correlate by request/task/agent/tool ID |

## Keep distinct responsibilities distinct

- **Orchestrator:** owns the task graph and state transitions.
- **Agent runtime:** executes an agent turn, system prompt and tool loop.
- **Workflow engine:** handles durable waits, timers, resumability and retries across process restarts.
- **Event bus:** distributes messages/events among components.
- **Model gateway:** normalizes provider requests and routing.
- **MCP gateway:** exposes external tools/resources/prompts through a protocol.
- **Capability registry:** describes, versions, enables and audits tools/plugins/skills.
- **Policy engine:** evaluates permissions independently of the model.

Hermes Agent may be evaluated as an agent runtime/skills foundation. LangGraph may be evaluated as an orchestrator. Temporal may be evaluated for durable workflows. NATS may be evaluated for event transport. LiteLLM may be evaluated as a model gateway. These are examples, not a mandate to deploy all of them.

## Deployment shapes

1. **Single-process/modular monolith:** small apps, desktop tools, single-user environments.
2. **Local desktop + workers:** desktop UI with managed backend processes and isolated execution workers.
3. **Cloud modular services:** independent services where deployment/scale boundaries justify them.
4. **Hybrid local/cloud:** local UI, privacy-sensitive memory or device access plus optional remote model/worker execution.

Select deployment after checking target OS, offline requirements, hardware, data residency, uptime and operational capacity.

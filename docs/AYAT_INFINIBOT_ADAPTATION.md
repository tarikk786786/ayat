# AYAT — InfiniBot OS Architecture Adaptation

**Reference repository:** https://github.com/MrYungCEO/infinibot-os  
**Reference reviewed:** public README, repository metadata, source tree, license and notice files as available on 7 December 2026  
**AYAT target:** https://github.com/tarikk786786/ayat  
**AYAT branch:** `fix/ayat-runtime-unification`

## 1. Executive decision

InfiniBot is a useful reference for productising an AI assistant into an AI operating environment. Its strongest patterns are a persistent local gateway, multiple specialist agents and sessions, resumable background work, projects and a work queue, scoped integrations, a secure local-only lane, local voice, browser profiles, plugin manifests, scheduled automation, file understanding, a knowledge graph, phone pairing and multi-device federation.

**AYAT must not become a fork or a second InfiniBot.** AYAT remains the single assistant, with its own identity, desktop application, dashboard and Python/FastAPI backend. Use InfiniBot to learn from its product boundaries, state models, security controls, onboarding and UI workflows. Implement compatible features in original AYAT code and reuse AYAT modules wherever possible.

The reference repository describes itself as source-available under FSL-1.1-ALv2, not OSI open source. Its license defines a Competing Use restriction; the NOTICE also identifies a proprietary cloud fleet control plane under `src/fleet/**` and `deploy/fly/orchestrator/**`. Therefore:
- Do not copy, port, vendor, translate or adapt InfiniBot source code, tests, UI assets, prompts, plugin code or proprietary cloud components into AYAT.
- Do not bundle InfiniBot or its proprietary cloud fleet.
- Do not assume that a public GitHub repository or the FSL grant gives AYAT permission to create a competing commercial derivative.
- Use only high-level product ideas and independently authored implementations unless the rights holder grants written permission and counsel confirms the intended use.
- Preserve AYAT's own upstream notices and license. Do not change AYAT's license to match InfiniBot.

## 2. What the reference provides

Based on its README and repository structure, the reference describes the following capability groups:

1. **Gateway and control plane:** a persistent gateway, CLI, typed RPC surface, health/status, authentication, sessions and remote access.
2. **Multi-agent runtime:** main agent with specialist sub-agents, parallel sessions, group chat/shared context, agent concurrency gates and live agent map.
3. **Agent backends:** provider APIs, local Ollama/vLLM, and official coding-agent CLIs such as Claude Code, Codex, Gemini CLI, OpenCode and related tools.
4. **Projects and execution:** project workspaces, kanban, agent-runnable tasks, repository attachment, deploy branch/health and safe cleanup/restore.
5. **Secure Mode:** a separately locked local-only lane, model allowlist, tool allowlist, encrypted vault, sealed files and private local research.
6. **Knowledge and files:** notes, memory, OCR, local video analysis, file viewer, project knowledge graph and links between projects/tasks/files/CRM/memory.
7. **Voice and channels:** local voice, voice sessions, chat channels, external messaging integrations and optional phone pairing.
8. **Browser and computer access:** browser agent with named profiles and saved logins; tool access to user-authorised applications.
9. **Extensibility:** MCP server/client, skills, saved workflows and a plugin format.
10. **Automation:** scheduled jobs, goal runs, work queue, approvals and status reports.
11. **Multi-device operation:** optional federation across user-owned machines, including private-network connectivity.
12. **Operations and safety:** auth/pairing, access controls, agent sandboxing, diagnostics, audit and explicit approval for risky actions.

These are product capabilities described by the reference; this document does not claim that AYAT currently implements them all.

## 3. AYAT mapping: reuse first, build only gaps

| InfiniBot concept | AYAT destination | Decision |
|---|---|---|
| Persistent gateway / typed RPC | `dashboard/server.py`, FastAPI lifecycle, existing API routes | Strengthen the existing API as the canonical local gateway. Add versioned schemas, authentication, health, request IDs and lifecycle management; do not create another Node gateway. |
| Agent sessions and sub-agents | `core/orin_control_plane.py`, `agents/*.md`, `core/tasks/` | ORIN remains the planner/control plane; task profiles are specialists. Link parent/child IDs, budgets, shared task context and concurrency limits. |
| Agent concurrency gate | `core/tasks/engine.py` | Add bounded global/per-agent concurrency and fair queues; default one active worker on ECO profile. |
| Live agent map | React dashboard | Visualise actual task state/events only. Do not animate fake agents or invent progress. |
| Group chat/shared context | `core/conversation_engine.py`, memory services | Add explicit participant/agent identity, per-turn context policy and deduplication. Never mix private memory across unrelated agents. |
| Provider/official CLI backends | `core/brain_orchestrator.py`, `providers/`, `core/tasks/brain.py` | Keep one provider registry. Add CLI adapters only when installed and user-authorised; never scrape subscription sessions or bypass provider terms. |
| Projects and kanban | Existing dashboard + persistent project/task store | Add project entity linked to tasks, files, notes, repo and activity. Avoid a separate project database if SQLite can own it. |
| Git repository attachment | Existing GitHub integration / controlled local Git actions | Read status and branch health first. Require confirmation for checkout, reset, clean, delete, push, deploy or destructive operations. |
| Deploy branch and restore | Existing Git/deployment integrations | Show branch and deployment status; create backups/restore points before cleanup. Never silently deploy. |
| Secure Mode | Provider router + tool policy + memory scope + encrypted secret storage | High-priority feature. Build a distinct session policy that refuses cloud models, remote MCP, cloud transcription and unapproved tools. Verify local-only at runtime, not by UI label alone. |
| Encrypted vault/sealed files | Existing memory/config/key storage | Use Windows DPAPI/Credential Manager or a maintained OS keyring abstraction; do not invent cryptography. Encrypt sensitive local files and redact logs. |
| File viewer / OCR | Existing file processor and vision modules | Local-first, opt-in indexing, bounded file types/size, malware-safe parsing and provenance. |
| Local video analysis | Existing vision pipeline | Sample frames on demand; no always-on recording. No raw video retention by default. |
| Knowledge graph | SQLite relational links + dashboard graph view | Start with explicit entities/edges for projects, tasks, files, notes, agents and memory. Avoid a heavyweight graph database. |
| Local voice default | `core/voice_router.py`, `core/audio_intelligence.py`, desktop audio path | Unify session state/policy while keeping transport-specific audio implementations. Keep push-to-talk default and explicit mute/consent. |
| External channels | Existing integrations/plugins | Add only user-requested channels; isolate credentials and inbound webhook verification. |
| Browser profiles | Existing browser actions | Separate named profiles and isolated contexts; never expose saved cookies to LLM prompts. |
| MCP server/client | Existing MCP registry | Complete real protocol handshake/discovery/invocation. Use one tool registry and one policy gateway. |
| Plugins and workflows | Existing plugin/action loader and skills | Define manifest, permissions, lifecycle, version, integrity, health, enable/disable and uninstall. Third-party plugins disabled until explicitly trusted. |
| Scheduled jobs / goal runs | Existing automation/task engine | Use persistent schedules, idempotency, run history, quotas and approval gates. No autonomous recurring sensitive action by default. |
| Phone pairing | Dashboard + authenticated pairing endpoint | Optional future feature. Short-lived one-time pairing codes, device revocation, TLS and least privilege. |
| Federation | Future multi-node transport | Not in the initial build. First make single-PC operation reliable; later use authenticated node identity and explicit trust. |
| Secure approvals | ORIN approval records + action gateway | Every approval must bind to the exact action, arguments, resource, user, expiry and task. Agents cannot approve their own actions. |
| Diagnostics / doctor | Dashboard health service | Build one capability-health inventory: present, configured, installed, healthy, tested, blocked, with reason and last check. |

## 4. Product architecture for AYAT

Keep the architecture modular but single-process by default on the older Windows PC:

```text
Desktop / TV dashboard / Web / optional phone
                    |
           AYAT local gateway
      auth · pairing · session · event IDs
                    |
           Conversation runtime
   persona · locale · memory · emotion · voice
                    |
              ORIN planner
        task plan · risk · delegation
        /       |       |        \
     NOVA      VESK    LUMA      KIRA
   research   actions  vision  companion
        \       |       |       /
              TaskEngine
      bounded workers · checkpoints
                    |
          Capability/tool gateway
       native tools · MCP · plugins
                    |
        Provider and CLI adapters
       Gemini · Ollama · configured APIs
                    |
        SQLite + local file vault
 projects · tasks · events · graph edges
                    |
       DASH observability / approvals
```

Do not make each specialist a separate Windows service. They should be logical agent roles, sharing the existing runtime and respecting separate permissions and context scopes. Only isolate a process when an execution tool requires it.

## 5. New AYAT product features to prioritise

### P0 — Trustworthy runtime and task control
- Gateway health and authenticated API lifecycle.
- ORIN-to-TaskEngine link with one scheduler, persistent parent/child task IDs, restart recovery, cancellation and actual progress events.
- Action-bound approval records; server-side only.
- Global and per-agent concurrency limits, queue priorities, retry/backoff, timeout and cost/time budgets.
- Capability inventory that distinguishes implemented, installed, configured, connected, healthy and tested.
- Audit trail for model choice, agent delegation, tool request, approval, execution, result and error.

### P1 — Secure local-only mode
- Distinct Secure Mode session type and visible lock indicator.
- Strict allowlist of local model IDs and local tools; reject remote API, cloud STT/TTS, remote MCP and browser sync.
- Local memory scope and local-only retrieval.
- Encrypted secrets/vault via OS keyring; redact keys, tokens and personal data from logs.
- A preflight check that fails closed when a requested service cannot prove it is local.
- User can export/delete secure-session data; no hidden cloud telemetry.

### P1 — Project workspaces and knowledge graph
- Project pages with overview, kanban/work queue, linked files, notes, Git repo, runs and activity.
- A project can be attached to an existing local folder/repository after user selection.
- Task records link to project, agent, parent task, files, approvals and final report.
- Knowledge graph initially uses SQLite tables and indexes; graph visualisation is a dashboard view, not a separate database.
- Local file OCR and optional video frame extraction with size limits and user consent.
- Provenance for every extracted fact, document and memory item.

### P1 — Agent roster and group sessions
- Agent profiles define purpose, model preference, allowed tools, memory scope, max turns, time budget and concurrency.
- Main AYAT assistant remains the user-facing companion and coordinator.
- NOVA, ORIN, VESK, LUMA, KIRA, DASH and LOOP remain logical specialist domains, not independent competing brains.
- Group session shows who contributed, what each agent did, shared facts and unresolved decisions.
- Every agent has an isolated context by default; explicit shared project context only.
- A sub-agent cannot grant itself new permissions or approve another agent's actions.

### P2 — Browser profiles, integrations and plugins
- Named browser profiles with isolated storage and explicit origin allowlists.
- Keep passwords/cookies in browser storage; never place secrets in prompts or logs.
- Plugin manifest includes ID, version, author, signature/hash, entry point, permissions, data access, network hosts, resource limits, install source and uninstall action.
- Third-party plugins are disabled by default until the user reviews and enables their permissions.
- MCP tools are registered through the same capability gateway as native tools.
- Add external channels one at a time with webhook signature verification, scoped credentials, rate limits and deduplication.

### P2 — Local voice and phone
- Local speech pipeline with explicit device selection, VAD, interruption/barge-in, playback control and health status.
- Push-to-talk default; wake-word and continuous listening are opt-in.
- Hindi, Urdu, Hinglish and Indian English routing with transcript correction.
- Phone pairing is a later optional companion surface, not a prerequisite to desktop operation.
- Pairing uses expiring one-time code, explicit device approval, revocation and least privilege.

### P3 — Federation and always-on operation
- Only after single-PC gateway, task persistence, audit, recovery and permissions pass acceptance tests.
- Each node gets an identity, capability list, trust status and revocation.
- Route tasks only to explicitly trusted nodes; private network/Tailscale optional.
- No public gateway exposure by default.
- Scheduled work uses local scheduler first; remote worker execution is opt-in.

## 6. Secure Mode policy

Secure Mode must be an enforced execution policy, not a visual theme.

A secure session must:
1. Pin a verified local model provider and model identifier.
2. Reject all non-local endpoints, including remote OpenAI-compatible URLs.
3. Disable cloud search/fetch unless a separately reviewed local proxy is explicitly selected.
4. Disable remote MCP servers and third-party plugins by default.
5. Restrict filesystem access to selected secure roots.
6. Store session memory and artifacts in the encrypted local vault.
7. Redact sensitive prompt and tool data from telemetry.
8. Show a visible lock state and active provider in the UI.
9. Stop the operation if any dependency cannot prove its local-only status.
10. Record a minimal local audit event without storing secrets or raw sensitive content.

## 7. Agent and task contract

Each task must have:
- Stable `task_id`, `parent_task_id`, `project_id`, `session_id`, `trace_id`.
- User intent, acceptance criteria, owner agent, requested capabilities and context references.
- Risk class, approval policy, budget, deadline and retry policy.
- State: `draft`, `awaiting_approval`, `queued`, `running`, `waiting`, `completed`, `failed`, `cancelled`.
- Append-only event history, checkpoints, tool receipts, output files and final summary.

Agent manifest fields:
- `id`, `name`, `purpose`, `enabled`, `model_policy`, `tools_allowlist`, `memory_scope`.
- `max_parallel_runs`, `max_rounds`, `time_budget_seconds`, `token_budget`.
- `approval_policy`, `network_policy`, `filesystem_roots`, `output_contract`.

## 8. Old-PC and 55-inch TV operating profiles

Start with ECO:
- One active background task by default.
- No background camera, no automatic video indexing and no GPU daemon.
- No Docker, Qdrant, NATS, Grafana or other always-on infrastructure.
- SQLite, local files and existing FastAPI/React/PyQt stack only.
- Lazy-load vision/OCR and local models; show their memory/disk cost before download.
- Reduce dashboard animation and polling when idle.
- TV layout uses large readable type, high contrast, safe margins and remote/keyboard navigation; keep dense controls in secondary panels.

BALANCED can enable two workers and optional local wake-word after a measured hardware check. PERFORMANCE is manual and requires a benchmark.

## 9. Implementation order and acceptance tests

### Phase A — Architecture and baseline
- Read AYAT project bible, requirements ledger, AGENTS.md, security docs, current runtime audit and task engine source.
- Build an accurate module map and capability inventory.
- Acceptance: no duplicate service; no UI feature claims without an implementation path.

### Phase B — Gateway and task runtime
- Reuse application lifecycle and the existing TaskEngine.
- Bridge dashboard tasks to ORIN and the same TaskEngine singleton.
- Add idempotency, queue/concurrency controls, cancellation, restart recovery and server-side approval.
- Acceptance: task created in dashboard is the same task in ORIN and TaskEngine; restart resumes safely; no duplicate run; approval is bound to exact action.

### Phase C — Secure Mode
- Implement local endpoint verification, tool allowlist, local memory scope, encrypted secrets and fail-closed policy.
- Acceptance: attempt to call a remote provider/MCP endpoint in Secure Mode and verify it is blocked; confirm no secrets in logs.

### Phase D — Projects and knowledge
- Add project/task/file/note/Git relations in SQLite with migration and backup.
- Add kanban, project detail, activity and knowledge graph UI.
- Acceptance: create project, attach a repository, create task, attach file, search note and restart without losing links.

### Phase E — Agent roster and sessions
- Formalise profiles, context scopes, group chat and concurrency.
- Acceptance: parallel research and writing tasks remain isolated and visible; cancellation works; no agent can escalate its permissions.

### Phase F — Plugin/MCP/browser
- Manifest, trust, lifecycle, origin/profile isolation, protocol health and tool gateway.
- Acceptance: install a harmless local test plugin, deny undeclared permission, disconnect MCP server and recover without duplicate tools.

### Phase G — Voice, channels and phone
- Unified voice state machine, optional wake-word, selected channel connectors and secure pairing.
- Acceptance: mute, permission denial, device unplug, barge-in, webhook replay, device revoke all work.

### Phase H — Federation and release
- Only after earlier phases pass; signed node identity, trusted routing, secure remote transport and rollback.
- Acceptance: untrusted node rejected; revoked node cannot reconnect; no public unauthenticated endpoints.

## 10. Test and delivery discipline

- Add tests beside each changed module and a small end-to-end test per phase.
- Run Python compile/import and AYAT tests, dashboard typecheck/build and API tests.
- Verify on the actual supported Windows PC before claiming desktop/microphone/camera support.
- Measure idle and active CPU/RAM/disk on ECO.
- Record test commands, environment, output and failures in the PR.
- Keep a rollback plan and schema migration downgrade/backup path.
- Do not merge a phase if it breaks the current desktop entry point or Gemini Live path.
- Never fabricate demo data as a substitute for live system state.

## 11. Reference paths and license sources

Primary source:
- Repository: https://github.com/MrYungCEO/infinibot-os
- README: https://github.com/MrYungCEO/infinibot-os/blob/main/README.md
- License: https://github.com/MrYungCEO/infinibot-os/blob/main/LICENSE
- Notice: https://github.com/MrYungCEO/infinibot-os/blob/main/NOTICE
- Security policy: https://github.com/MrYungCEO/infinibot-os/blob/main/SECURITY.md
- Third-party licenses: https://github.com/MrYungCEO/infinibot-os/blob/main/THIRD_PARTY_LICENSES.md

Useful source-tree areas to study as architectural evidence (not to copy):
- `src/gateway/`: gateway, authentication, RPC, lifecycle, health and event transport.
- `src/agents/`: agent runtime, tool policies, concurrency, sandboxing, CLI backends, model routing and memory search.
- `src/agents/sandbox/`: sandbox configuration, workspace and tool policy.
- `docs/concepts/`: multi-agent, sessions, memory, queue, streaming and architecture.
- `docs/gateway/`: gateway security, auth, health, remote access and sandbox policy.
- `docs/autonomy/`: scheduled tasks, goal runs and approvals.
- `docs/channels/`: external channel setup and routing.
- `docs/nodes/`: audio, camera, media understanding and voice wake.
- `ui/src/`: control UI implementation.

## 12. Current implementation status

This document is an architecture adaptation plan. It does not claim the above InfiniBot-inspired features are already built in AYAT.

The existing AYAT branch has a local provider routing repair, regression test addition, branding/doc corrections, runtime audit, and a narrow dashboard task-approval hardening. The ORIN/TaskEngine dashboard bridge, Secure Mode, project/knowledge graph UI, agent roster/session model, plugin manifest lifecycle, complete MCP runtime, unified voice manager and federation remain future implementation phases.

**Do not merge or release based on documentation alone.** Every phase must be implemented, tested and verified on the actual Windows target.

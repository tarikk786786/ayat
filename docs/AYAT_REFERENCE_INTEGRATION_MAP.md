# AYAT — Reference Integration Map

**Generated:** 2026-12-09 (GitHub API + raw README + sparse `git/trees` listing; no full history clones)  
**Purpose:** Verify dashboard / AI-organisation reference repos for reuse into AYAT React OS (**Command Center** + **AI Organisation Office**).  
**Rule:** Status is evidence-based. Do not invent repos. `Integration: PENDING` until code is adapted under AYAT licence/architecture constraints.

**AYAT destinations (current tree):**

| Surface | Path |
|---|---|
| Command Center | `dashboard/web/src/components/CommandCenter.tsx` |
| AI Organisation Office | `dashboard/web/src/components/OrganisationOffice.tsx` |
| Agents & Tasks panel | `dashboard/web/src/components/OsWorkspaces.tsx` (`AgentsTasksPanel`) |
| Companion / voice visual | `dashboard/web/src/visual/ParticleOrb.tsx`, `visual/tokens.ts`, `visual/store.ts` |
| App shell / nav | `dashboard/web/src/App.tsx` (`core` → Command Center, `office` → AI Office) |
| Backend orchestration | `core/tasks/`, `core/event_bus.py`, `core/brain_orchestrator.py`, `core/capability_*.py` |

---

## Primary dashboard / organisation repos

| Repo | URL | Status | Stack | Licence | Features / components worth adapting | Reuse files (upstream) | AYAT destination | Integration |
|---|---|---|---|---|---|---|---|---|
| **CrewSpace** | https://github.com/priyansh19/CrewSpace | **VERIFIED** (public, API 200, default `main`) | React 18 + Vite + Tailwind + R3F/Drei; Express 5 + TS; PostgreSQL + Drizzle; SSE; better-auth; pnpm monorepo (`server/`, `desktop-electron/`, `packages/*`) | **MIT** (`LICENSE` present) | 3D office with live agent desks/rooms/status badges; org chart; agent chat (SSE); memory graph + RAG; kanban; heartbeat scheduler; per-agent cost budgets; multi-company rail | `desktop-electron/src/renderer/pages/Office.tsx`, `pages/office/*` (`OfficeScene`, `OfficeFloor`, `Room`, `LiveDataBridge`, …); `pages/OrgChart.tsx`; `pages/MemoryGraph.tsx`; `components/KanbanBoard.tsx` / `taskboard/*`; `components/AgentChatPanel.tsx`; `components/Budget*.tsx`; `api/agents.ts`, `api/dashboard.ts`, `api/costs.ts`, `api/heartbeats.ts`; `server/src/services/heartbeat.ts`, `budgets.ts`, `agentMemoryExtraction.ts`; `server/src/routes/org-chart-svg.ts` | `OrganisationOffice.tsx` (office layout, dept desks, status badges); `CommandCenter.tsx` (activity / budget / heartbeat cells); `OsWorkspaces.tsx` AgentsTasksPanel (kanban-ish task board); `core/tasks/` + memory services for heartbeat/budget patterns | **PENDING** |
| **Atlas** | https://github.com/DCode-v05/Atlas | **VERIFIED** (public, API 200, default `main`) | Python 3.11+ FastAPI + Pydantic v2 + SSE; React 18 + Vite + TS + Tailwind + Zustand + `react-force-graph-2d`; optional Postgres; Amazon Bedrock/Mistral for live LLM (no mock mode) | **None declared** (GitHub `license: null`; `LICENSE` → HTTP 404). Treat as **unclear / all-rights-reserved until clarified** before copying code | Deterministic 100-agent org generator; A2A bus + need-to-know share/redact/deny/escalate; HITL approval queue; force-graph comms UI; SSE event contract (23 types); metrics strip; dept mini-map; conversation timeline | `atlas/org/generator.py`, `company.py`, `agent.py`, `taxonomy.py`; `atlas/policy/`; `atlas/hitl/`; `atlas/events/`; `atlas/bus/`; `atlas/api/`; `web/src/components/CommsGraph.tsx`, `DeptMiniMap.tsx`, `ConversationTimeline.tsx`, `MetricsStrip.tsx`, `GateBanner.tsx`, `TeamsPanel.tsx`, `NetworkPanel.tsx`, `ProjectsWorkspace.tsx`; `web/src/sse.ts` | `OrganisationOffice.tsx` (dept hierarchy, clearance-style roles — conceptual); `CommandCenter.tsx` (comms graph / metrics / HITL queue UX); `core/event_bus.py` + `core/tasks/` (SSE/event schema discipline); study only for Bedrock-specific LLM path | **PENDING** — licence gate first |
| **mission-control-v2** | https://github.com/diosastudio/mission-control-v2 | **VERIFIED** (public fork, API 200, default `main`) | Next.js 16 + TypeScript + SQLite; WebSocket + SSE; 32 panels; pnpm. **Fork of** `smolboon/mission-control` (README also references `builderz-labs/mission-control`) | **MIT** | Agent fleet management; task dispatch/queue; cost tracker; system monitor; office sprites / 2D office metaphor; agent squad / comms / audit / cron / eval / security panels; Skills Hub patterns | `src/components/dashboard/*` (`dashboard.tsx`, `stats-grid.tsx`, `widget-grid.tsx`, widgets); `src/components/panels/agent-squad-panel.tsx`, `agent-cost-panel.tsx`, `agent-comms-panel.tsx`, `cost-tracker-panel.tsx`, `activity-feed-panel.tsx`, `audit-trail-panel.tsx`, `exec-approval-panel.tsx`; `src/components/hud/connection-status.tsx`; `src/app/api/agents/**`, `tasks/**`, `system-monitor/route.ts`, `status/route.ts`; `public/office-sprites/**` (check Kenney / CC0 attributions in-tree) | `CommandCenter.tsx` (multi-panel shell, stats, cost, connection status); `OrganisationOffice.tsx` (office sprites / worker idle-walk metaphor, squad layout); `OsWorkspaces.tsx`; optional `core/` status/monitor API shaping | **PENDING** |
| **mission-control-dashboard** | https://github.com/crates/mission-control-dashboard | **VERIFIED** (public fork, API 200, default `main`) | Same family as above (Next.js / TS / SQLite mission-control fork of `smolboon/mission-control`; homepage `https://mc.builderz.dev`) | **MIT** | Same product surface as mission-control-v2: fleets, tasks, costs, real-time monitoring, CLI/GitHub sync claims in description. Prefer **diffing against sibling fork** rather than integrating twice | Same path layout as v2: `src/components/dashboard/*`, `src/components/panels/*`, `src/app/api/agents/**`, `tasks/**`, `public/office-sprites/**` | Same destinations as mission-control-v2 — **pick one upstream revision** (or `builderz-labs`/`smolboon` canonical) then map panels into Command Center | **PENDING** — consolidate with mission-control-v2 |
| **agency** | https://github.com/christag/agency | **VERIFIED** (public, API 200, default `master`) | Python 3.11+ / FastAPI / Jinja2 templates / Tailwind CDN; **no DB** (markdown + YAML frontmatter); CLI `agency`; integrations for Claude Code, Codex, Gemini, Aider, Goose, OpenCode, Pi, scripts, SDK | **AGPL-3.0** — copy/adapt carefully; derivatives may need AGPL compliance. Prefer **pattern study** over vendoring | Observe → Propose → Decide → Execute pipeline; fleet mission-control home; agent profiles/health; multi-tool integrations; scheduling/dispatch; file-backed memory; org edit admin | `agency/app.py`, `agency/cli.py`, `agency/dispatch/*`; `agency/integrations/agency/*`; `agency/workspaces/*`; templates `home.html`, `agents.html`, `agent_profile.html`, `proposals.html`, `decisions.html`, `observations.html`, `admin_org_edit.html`, `workspaces.html`; `kb/*.md`; `config.yaml.example` | `OrganisationOffice.tsx` (dept/groups, agent profiles, pipeline stages); `CommandCenter.tsx` (inbox / attention queue / fleet health); `core/tasks/` (observation→proposal→decision lifecycle concept); **do not paste AGPL code without legal sign-off** | **PENDING** — licence risk |
| **agent-status-dashboard** | https://github.com/andybaran/agent-status-dashboard | **VERIFIED** (public, API 200, default `main`) | Pure Python/Flask + vanilla JS; SQLite; Docker image on GHCR; tiny tree (~24 tracked paths) | **MIT** | Dynamic agent self-registration via status POST; multi-orchestrator filter; status cards; task links; working-time tracking; activity log; concurrency chart; staleness → idle; theme toggle; machine-readable `dashboard-instructions.md` for agent prompts | `dashboard.py` (primary); `dashboard-instructions.md`; `examples/multi_agent_demo.py`; `examples/claude.md`, `examples/copilot-instructions.md`; `requirements.txt`; `Dockerfile` | `CommandCenter.tsx` (agent status tiles, staleness, activity strip); `OrganisationOffice.tsx` (per-agent working time / current task); thin status ingest in `core/event_bus.py` or `core/tasks/` + optional `/api/agents` status fields; reuse prompt snippet pattern for ORIN agents | **PARTIAL** — `core.orin_control_plane.agent_presence_board()` + `/api/agents` presence fields; CC/Office tiles show working/waiting/idle/stale from real tasks (not a Flask vendor) |

### Notes on mission-control forks

- `diosastudio/mission-control-v2` and `crates/mission-control-dashboard` are both **forks** of `smolboon/mission-control` (API `parent`/`source`).
- Upstream/README branding also points at `builderz-labs/mission-control` (API 200). For AYAT, research **one** lineage deeply; treat the two listed forks as alternate checkouts of the same product family.

### Atlas licence honesty

Atlas is useful for Command Center / org UX, but GitHub reports **no SPDX licence** and raw `LICENSE` is **404**. Do not vendor source until the owner clarifies terms.

---

## Voice visualisation quick checks

| Repo / query | URL / result | Status | Stack | Licence | Features | Reuse files | AYAT destination | Integration |
|---|---|---|---|---|---|---|---|---|
| **voiceorbs** | https://github.com/amunozdev/voiceorbs | **VERIFIED** (public, API 200; demo https://voiceorbs.vercel.app) | TypeScript / Next.js gallery; copy-paste React orbs (CSS, canvas, WebGL/R3F); Vitest | **MIT** | **7-state contract**: `idle` \| `connecting` \| `listening` \| `thinking` \| `speaking` \| `error` \| `disabled`; shared `levelRef` audio reactivity; reduced-motion; provider adapters (Realtime, Vapi, LiveKit, ElevenLabs) | `src/registry/lib/orb-state.ts`, `orb-status.tsx`, `use-audio-level.ts`, `use-orb-animator.ts`, `use-orb-level.ts`, `use-reduced-motion.ts`; preferred orbs e.g. `src/registry/orbe/pulse-orb/*`, `particles-orb`, `nebula-orb`, `gooey-orb`; `examples/voice-assistant/` | Align states with `dashboard/web/src/visual/tokens.ts` + `ParticleOrb.tsx` / `visual/store.ts`; optional orb swap in Command Center companion **cell only** (not full-bleed); Voice Studio panel in `OsWorkspaces.tsx` | **PARTIAL** — AYAT-branded `SupportOrb` (web) + `gui/support_orb.py` (EXE); Motion/AutoAnimate chrome shipped; not a vendor copy of every orb |
| **Voice_Blobs** | https://github.com/ShejalPandey/Voice_Blobs | **VERIFIED** (public, API 200) — this is the hit for **“Voice_Blobs”** | React + Vite + Three.js / R3F + Web Audio; three experiments `blob1/`, **`blob2/`**, `blob3/` | **None declared** (`license: null`; `LICENSE` → 404) | Blob 1 liquid glass; **Blob 2** = 50k particle cloud (freq-domain); Blob 3 gradient sphere→ring. Repo commits `node_modules` (tree ~29k entries) — **do not clone recursively**; pull only `blob2/src/App.jsx` | `blob2/src/App.jsx` (ParticleBlob), `blob2/src/main.jsx`, `blob2/package.json`; screenshots under `screenshots/blob2.png` | Study particle displacement / additive glow ideas for `visual/ParticleOrb.tsx`; **licence unclear — patterns only until clarified** | **PENDING** |
| Search **`blob-2`** (repo name / voice viz) | GitHub `search/repositories?q=blob-2+in:name…` and `Voice_Blobs` / code search | **No dedicated public voice-viz repo named exactly `blob-2`** found. Name hits are unrelated (e.g. Azure blob storage samples, `blobbyvolley2`). The relevant artifact is **`ShejalPandey/Voice_Blobs` → directory `blob2/`** | — | — | — | — | Documented above under Voice_Blobs | **N/A — not a separate repo** |

---

## Recommended adaptation order (Command Center + AI Office)

1. **agent-status-dashboard** (MIT, tiny) → status cards, staleness, activity log into `CommandCenter.tsx` / Office (**IN PROGRESS** this pass).
2. **mission-control** lineage (MIT) → panel taxonomy / cost / squad / connection HUD into Command Center; office sprites optionally into `OrganisationOffice.tsx` (respect sprite attributions).
3. **CrewSpace** (MIT) → 3D/2.5D office + org chart + heartbeat/budget concepts into `OrganisationOffice.tsx` / `core/tasks/`.
4. **Atlas** → UX/event-contract ideas only until licence clarified; need-to-know / HITL patterns for `core/` governance.
5. **agency** → pipeline & multi-tool org patterns as **design reference**; AGPL blocks casual code copy.
6. **voiceorbs** (MIT) → **PARTIAL** (`SupportOrb`); **Voice_Blobs/blob2** patterns-only (no licence) — do not vendor.

---

## Honesty log

| Claim | Evidence |
|---|---|
| All six primary URLs exist | GitHub API HTTP **200** for each on 2026-12-09 |
| No primary URL was 404 | Confirmed |
| No primary URL was private | `private: false` on all six |
| Atlas / Voice_Blobs licence | API `license: null` + raw `LICENSE` 404 — **not invented as MIT** |
| `blob-2` as standalone voice viz repo | **Not found**; use `Voice_Blobs/blob2` |
| Integration status | All rows remain **PENDING** (research only; no vendor merge in this doc pass) |

Related stub context (avatar / agent frameworks / webview) may live in other planning docs; this file’s mandatory filled rows are the dashboard + voice references above.

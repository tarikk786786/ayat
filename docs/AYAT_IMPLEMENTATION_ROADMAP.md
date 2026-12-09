# AYAT — Implementation Roadmap

Rollback point: `main` @ `3c52bfa`. Work branch pattern: `cursor/<name>-705a`.

## PHASE A — AUDIT (this delivery)

- [x] Repository discovery
- [x] Baseline tests recorded (`docs/audit-baseline/`)
- [x] Feature matrix + gap analysis
- [x] Architecture docs set

## PHASE B — ARCHITECTURE SPECS

- [x] Master / agent / model / memory / capability / MCP / security / events docs
- [ ] Architecture diagrams rendered in canvas + mermaid in docs (ongoing)
- [ ] API contract changelog for ORIN façade

## PHASE C — CORE (in progress on `cursor/master-audit-architecture-705a`)

1. [x] Port/adapt PR #1: keyless local providers + conversation local-only honor  
2. [x] ORIN approve → TaskEngine dispatch + status sync  
3. [x] Fail-closed client approval flags on sensitive dashboard routes  
4. [~] Shared execution metadata via ORIN result JSON + runtime_task_id (full ExecutionRecord schema still Phase C+/E)  
5. [x] Branding README/setup identity fix  
6. [x] Tests for local chain + ORIN lifecycle (`test_ayat_suite` 8/8)  
7. [x] Changelog entry  

**Out of scope for C:** LiteLLM, LangGraph, new vector DB, full MCP SDK.

## PHASE D — CAPABILITIES

- [x] Honest MCP statuses + client manager MVP (stdio echo server test via `tools/mcp_echo_server.py`)
- [x] Skill test = real smoke invoke (`core/skill_smoke.py`, `ayat_echo_smoke` fixture)
- [x] Capability lifecycle state machine (`core/capability_lifecycle.py`)
- [x] HTTP MCP transport (streamable-http + SSE via official SDK; echo fixture covers HTTP)

## PHASE E — INTELLIGENCE

- [x] Memory façade across domains (`core/memory_facade.py`, `/api/memory/retrieve`)
- [x] Specialist profile routing (VESK→executor, KIRA→companion, DASH→monitor, NOVA→researcher)
- [x] Shared prompt/context builder (`core/prompt_context.py`, `/api/context/shared`)
- [x] Capability Center UI wired to skill smoke + lifecycle (Skills tab + Test)
- [x] Wire shared context into web conversation + desktop Live (Live keeps legacy memory core)

## PHASE F — INTERACTION / DESKTOP EXE

- [x] Dual-surface rule (desktop `gui/` + web) — see `AGENTS.md` + `docs/AYAT_DESKTOP_EXE_PLAN.md`
- [x] EXE-0/1: WebView2 plan + frozen `%LOCALAPPDATA%/AYAT` paths + Browser/Web OS pages
- [ ] EXE-2/3: embed local dashboard + in-Qt WebView2 (`qtwebview2`) on Windows
- [ ] Adapt PR #2 Whisper mic path
- [ ] Voice barge-in / diagnostics honesty
- Playwright stays **automation-only** (not the visible browser)

## PHASE G — RELIABILITY

- Real automation executor
- Tracing correlation IDs end-to-end
- Cancellation/resume drills

## PHASE H — POLISH

- Dashboard Approval Center + truthful panels
- Resource profiles enforced
- Docs/ledger sync; dependency register updates
- Windows E2E verification on user machine

## Definition of done per phase

Implementation + tests + regression of `test_ayat_suite` + docs + changelog + commit (push when authorized).

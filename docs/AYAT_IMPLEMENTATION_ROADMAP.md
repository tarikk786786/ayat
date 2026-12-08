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

## PHASE C — CORE (next implementation)

1. Port/adapt PR #1: keyless local providers + conversation local-only honor  
2. ORIN approve → TaskEngine dispatch + status sync  
3. Fail-closed client approval flags  
4. Shared `ExecutionRecord` minimal schema  
5. Branding README/setup identity fix  
6. Tests for local chain + ORIN lifecycle  
7. Changelog entry  

**Out of scope for C:** LiteLLM, LangGraph, new vector DB, full MCP SDK.

## PHASE D — CAPABILITIES

- Honest MCP statuses + client manager MVP (one stdio echo server test)
- Skill test = real smoke invoke
- Capability lifecycle state machine

## PHASE E — INTELLIGENCE

- Memory façade across domains
- Specialist profile routing (map ORIN agents → TaskEngine profiles)
- Shared prompt/context builder for desktop+web (without killing Live)

## PHASE F — INTERACTION

- Adapt PR #2 Whisper mic path
- Voice barge-in / diagnostics honesty
- Choose primary browser approach (Playwright-first likely)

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

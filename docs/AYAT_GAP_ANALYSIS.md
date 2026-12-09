# AYAT — Gap Analysis

**Baseline:** `main` @ `3c52bfa`  
**Target:** Unified Personal AI Operating System (see master architecture)

## Priority gaps (P0 — correctness / safety)

| ID | Gap | Evidence | Target phase |
|---|---|---|---|
| G-P0-01 | Dashboard tasks never execute | `/api/tasks` → SQLite only; approve is SQL UPDATE | **Closed on audit branch** (ORIN→TaskEngine) |
| G-P0-02 | Client can supply `approved=true` | smart-home, terminal, capabilities, tasks on main | **Closed on audit branch** (server + CapabilityCenter) |
| G-P0-03 | Automation “run” fakes success | `mark_automation_run` + notification | Phase G / Nine |
| G-P0-04 | MCP shown READY/ACTIVE without connection | seeded `ayat_store` defaults | Phase D / Six |
| G-P0-05 | Skill “test” ≠ execution | READY flag check | Phase D / Five |
| G-P0-06 | Local Ollama excluded without API key | `build_provider_chain` requires key | **Closed on audit branch** |
| G-P0-07 | `validate_tool_permission` unused on Live tool path | brain_orchestrator vs confirm.py | Phase C+/Ten |
| G-P0-08 | `secretstore.protect` may fail-open to plaintext | secretstore | Phase Ten |

## Priority gaps (P1 — architecture unity)

| ID | Gap | Evidence | Target phase |
|---|---|---|---|
| G-P1-01 | No single orchestration interface | Live, chat, ORIN, TaskEngine diverge | Phase C / One |
| G-P1-02 | No shared execution contract | Missing correlation/task schema across surfaces | Phase C |
| G-P1-03 | Specialists are labels only | `SPECIALIST_AGENTS` dataclass | Phase E / Three |
| G-P1-04 | Dual conversation transports share little | main.py vs conversation_engine | Phase C/E |
| G-P1-05 | Memory domains fragmented | JSON + SQLite + vault | Phase E / Four |
| G-P1-06 | Web mic language pinned en-IN | ConversationPanel | Phase F / Seven |

## Priority gaps (P2 — product completeness)

| ID | Gap | Target phase |
|---|---|---|
| G-P2-01 | Branding README/setup still Mark LVIII/LIV | **Mostly closed** (JARVIS salt/tokens remain → H) |
| G-P2-02 | No LiteLLM / capability-aware gateway | Phase Two (evaluate) |
| G-P2-03 | No real MCP SDK manager | Phase Six |
| G-P2-04 | Browser stack not single primary approach | Phase Eight |
| G-P2-05 | Observability not OTel/Langfuse-grade | Phase Eleven |
| G-P2-06 | Resource profiles not enforced at startup | Phase Thirteen |
| G-P2-07 | Adaptation matrix overclaims “IMPLEMENTED” | Docs honesty pass |
| G-P2-08 | Legacy JARVIS crypto/session naming | Phase H |
| G-P2-09 | Wake word model `hey_jarvis` | Phase F/H |
| G-P1-07 | Orphan `core/llm_client.py` | Cleanup / Phase Two |
| G-P1-08 | Orchestrator model names ≠ gemini ladders / providers | Phase Two |
| G-P1-09 | Desktop vs web MCP registries diverge | Phase D |

See also `docs/AYAT_AUDIT_FOLLOWUPS.md`.

## Progress on this branch

- Phase C adapted PR #1 patterns: G-P0-01/02/06 closed; G-P1-01 partial.  
- PR #2 (Whisper mic) still pending → G-P1-06.

## Non-goals for early phases

- Replacing Gemini Live with text-only chat
- Mandatory GPU / heavy local LLM auto-start
- Installing LangGraph, Temporal, Qdrant, Letta, Mem0 simultaneously
- Six separate agent OS processes
- Rewriting React or Qt UIs wholesale

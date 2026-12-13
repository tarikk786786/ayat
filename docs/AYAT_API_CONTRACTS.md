# AYAT — API Contracts (single-brain unification, Phase 1)

Status: **contract definition, grounded in existing interfaces (verified
2026-12-14)**. This document defines the target seams; it does not claim the
three brain stacks are already collapsed (ADR-003). Qt HUD is the primary
shell (ADR-004, decided 2026-12-14).

## 1. Conversation turn (the one entry)

```python
# core/conversation_engine.py:336 (existing, authoritative)
chat_turn(
    user_text: str,
    *,
    conversation_id: str = "default",
    task_type: str = "main_conversation",
    agent_id: str = "KIRA",
    cancel_event: threading.Event | None = None,
) -> dict[str, Any]
```

Contract (existing behavior, preserved):
- Returns `{ok, conversation_id, reply, ...}`; empty input →
  `{ok: False, error: "Empty message"}`; cancelled →
  `{ok: False, cancelled: True}` at every checkpoint.
- Persists user+assistant messages (`add_message`), detects language/emotion
  (`core/human_voice/language_intel.py`, `emotion_layers`), routes voice
  (`route_voice`), logs via event bus (`CONVERSATION` OK/FALLBACK).
- Local companion fallback (`_local_companion_reply`) when no LLM replies —
  provider outage must never crash the turn.

Modes behind this entry (ADR-003 collapse plan, in order):
1. `gemini_live` — `main.py` JarvisLive session (desktop voice). Target:
   expose as a provider behind `chat_turn`/streaming equivalent.
2. `provider_chain` — `_try_llm_reply` → `core/gemini.py:call()` ladders.
3. `engine_pipeline` — `providers/engine_pipeline.py` VAD→STT→LLM→TTS for
   dashboard/phone audio turns.

All modes share: routing (`BrainOrchestrator.route_task`), permission gate,
memory read/write, event publication, cooperative cancellation.

## 2. Provider routing

```python
# core/brain_orchestrator.py
BrainOrchestrator.route_task(task_type, has_vision=False) -> dict
BrainOrchestrator.build_provider_chain(...) -> (17 provider specs, cooldowns)
BrainOrchestrator.mark_cooldown(model_id, seconds=60) / is_in_cooldown(...)
BrainOrchestrator.context_budget_trim(messages, max_chars=28_000)
select_resilient_provider(...)  # core/brain_orchestrator.py:512
# core/gemini.py
call(contents, tier=FAST, config=None, ...) / text(...) / as_json(...)
usable_rungs(ladder)  # skips cooling/error rungs
```

Rules: local-first/offline modes respected; quota (429) → cooldown + next
rung; missing key → next provider, never exception to caller; Ollama/LM
Studio/llama.cpp/vLLM are optional probes (0.6 s timeout), never required.

## 3. Tools & permissions

- Discovery: `core/action_loader.py:discover_actions()` — module-level
  `TOOL` dict in `actions/*.py` (20 active). Plugins: single file exposing
  `PLUGIN` + `run(parameters, player=None, session_memory=None) -> str`
  (AGENTS.md contract; never raises, never touches Qt).
- Gate: `BrainOrchestrator.validate_tool_permission(tool, args, approved)`
  + `core/permission_broker.py` (SQLite prompt/granted, audit log) +
  `core/confirm.py` UI-issued unforgeable tokens. Destructive patterns
  require explicit approval; no interface may bypass another's gate.
- MCP: `core/mcp/gateway.py` (`AyatGatewayMiddleware`, FastMCP) +
  `client_manager.py`. One gateway only.
- Long work: ORIN `create_task/dispatch_to_task_engine` (`core/orin_control_plane.py`)
  + `core/tasks/` TaskEngine + `core/autonomous_runtime.py` checkpoints
  (pause/resume/cancel across restarts). Agents map via
  `_AGENT_TO_PROFILE`; LUMA/LOOP currently fall back to `general` (ADR-010).

## 4. Memory

```python
# core/memory_facade.py (ONE facade; wraps memory/memory_manager.py + ayat_store)
retrieve(query, limit) -> hits        # personal/episodic/semantic/tasks/tools/knowledge/short-term
write(..., approved=False)            # approval-gated personal writes
index_semantic(text, ...)             # TF-IDF token index into SQLite (NOT embeddings)
correct(entry_id, new_text, approved=False)
delete(entry_id, approved=False)
export_memory_bundle() / purge_expired() / status()  # status() honestly reports local-tfidf-sqlite
# memory/memory_manager.py: remember/retrieve/search_memory/format_memory_for_prompt
```

Rules: secrets never stored as memory; deletes/corrections approval-gated;
prompt budget separate from storage cap (`PROMPT_CORE_CHARS=900`).

## 5. Events (one bus)

```python
# core/event_bus.py
publish(event_type, source, status, message, severity=..., duration_ms=..., ...)
subscribe(handler) / unsubscribe(handler)
list_events(...) / recent_ring_events(limit=50)
```

SQLite-persisted with secret redaction; pushed to Qt HUD (signals), `/os/`
(`/ws` + `/api/events/stream` SSE), and `/api/logs`. Voice events required
(per upgrade research): capture start/stop, VAD speech start/end, partial/
final transcript, first-token, first-audio, playback start/end, barge-in,
failure — correlated by turn id.

## 6. Voice

- Spoken contract: **Hinglish + Urdu only** (`core/voice_router.py`,
  `core/voice_pipeline.py`); female voice identity enforced; host without
  hi/ur voices honestly returns `NO_TTS_ENGINE`. English UI only.
- Cancellation: cooperative `cancel_event` + browser `AbortController` +
  `/api/chat/cancel`. Full-duplex barge-in per ADR-005 (default OFF until
  recorded-audio FP validation). EchoGuard dual-gate (`core/echo.py`).
- Threading (AGENTS.md): Qt main thread = widgets only; audio on asyncio
  loop in background thread; tools on worker threads via `player.*` only.

## 7. HTTP surface (dashboard/server.py, 127.0.0.1:8765)

Qt-primary packaging (ADR-004) keeps this as the secondary surface:
`/os/` (React 18/R3F web OS), `/api/chat*` (+cancel), `/api/music/*`,
`/api/islamic`, `/api/audio/status`, `/api/intelligence/*`, `/api/ops/*`,
`/api/autonomy/*`, `/api/proactive/*`, `/api/events/stream`, `/ws`,
`/api/logs`, phone pairing (QR + Bearer, LAN only — never public exposure).
Auth: Bearer/PIN pairing; secrets redacted in traces/exports.

## 8. Honest-status rules (all interfaces)

- Every displayed state comes from a real event/return value — no fake
  progress, no sample data as live memory, no dead buttons (mark
  unavailable explicitly).
- Outcomes: completed / partially_completed / blocked / failed /
  awaiting_approval / unverified. "Unverified" is a valid terminal state.
- Tests claim only what ran: use PASS / FAIL / NOT RUN with exact commands
  (AGENTS.md + handoff protocol).

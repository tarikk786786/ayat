# AYAT — Deep Audit Follow-ups

**Date:** 2026-12-09 (Asia/Calcutta)  
**Sources:** [Audit AI brain/ORIN/tasks](bc-e9b9c3a5-d23f-5a21-9134-ed9ea34fd8c1), [Audit voice/memory/MCP](bc-b69d3cd9-44af-5503-aa6f-6df2a7ce22fd), [Audit dashboard/UI surfaces](bc-d6bca8e4-4e7d-5a85-8eca-9d1225ba678b)  
**Branch at capture:** `cursor/master-audit-architecture-705a`

## Applied immediately after agent reports

| Finding | Action |
|---|---|
| Capability Center hardcoded `approved: true` | Changed to `approved: false`; UI shows APPROVAL_REQUIRED |
| Auto-login still said “Connecting to JARVIS…” | Copy → AYAT |
| `route_task().selected_model` unused in chat | Emit `ayat.brain.route` + attach suggestion on inference events (binding still Phase Two) |
| Phase C already fixed ORIN approve SQL-only / TaskEngine disconnect | Agents audited pre-fix `main`; docs note supersession |

## Additional gaps confirmed (not yet coded)

| ID | Finding | Phase |
|---|---|---|
| G-P0-07 | `BrainOrchestrator.validate_tool_permission` is test-only; Live tools use `confirm.py` | C+/Ten |
| G-P0-08 | `secretstore.protect` can fail-open to plaintext if crypto unavailable | Ten |
| G-P1-07 | `core/llm_client.py` has zero importers (orphan) | Two / cleanup |
| G-P1-08 | Orchestrator preferred model names ≠ `gemini._LADDERS` / provider defaults | Two |
| G-P1-09 | Desktop MCP page reads `config/mcp_servers.json`; web uses `ayat_store` | D |
| G-P1-10 | Three conversation paths (Live, Pipeline, web chat) + TaskEngine brain | C/E |
| G-P2-08 | Legacy JARVIS salt/token/session names remain in dashboard crypto | H |
| G-P2-09 | Wake word model still `hey_jarvis` | F/H |
| G-P2-10 | Many APIs have no React consumer (analytics, orin/runtime, voice/stack, settings, …) | H |
| G-P2-11 | `phonegate` is a stub (`can_ask` always false) | Ten |
| G-P0-03 | Automations mark run without executing action (reconfirmed) | G |
| G-P0-04 | MCP registry theater (reconfirmed) | D |
| G-P1-06 | Web ConversationPanel mic = browser SpeechRecognition, not `/api/voice/transcribe` | F |

## Status of earlier P0s after Phase C on this branch

| ID | Status |
|---|---|
| G-P0-01 ORIN→TaskEngine | **Closed on this branch** |
| G-P0-02 client approval on server routes | **Closed on this branch** (server forces false) |
| G-P0-06 local Ollama keyless | **Closed on this branch** |
| G-P2-01 README branding | **Closed on this branch** (infra JARVIS strings remain) |

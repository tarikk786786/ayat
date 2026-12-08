# AYAT — End-to-End Integration Audit & Fix Report

**Date:** 2026-12-09 (Asia/Calcutta)  
**Branch:** `cursor/master-audit-architecture-705a`  
**Baseline before this pass:** Phase Zero + Phase C + VXE V1  

## Verification commands run

| Check | Result |
|---|---|
| `python3 -m compileall core dashboard tools memory providers` | PASS |
| `PYTHONPATH=. python3 tools/test_ayat_suite.py` | **8/8 PASS** |
| `PYTHONPATH=. python3 tools/test_brain_and_factory.py` | **4/4 PASS** |
| `PYTHONPATH=. python3 tools/test_integration_honesty.py` | **4/4 PASS** |
| `PYTHONPATH=. python3 tools/test_dashboard_voice_transcription.py` | **2/2 PASS** |
| `cd dashboard/web && npm run build` | PASS (tsc + vite) |
| Playwright E2E / Windows Live session | **Not run** in this Linux cloud agent |

## Discovered → Fixed in this pass

| Issue | Fix |
|---|---|
| Automations `/run` marked success without executing action | `run_automation()` executes `notify`, `obsidian`, `orin_task`; unsupported types fail |
| MCP seeds claimed ACTIVE/READY | Seeds use REGISTERED/INTERNAL; `normalize_mcp_statuses()`; toggle never claims CONNECTED |
| Skill `/test` only compared READY string | `smoke_test_skill()` checks deps + SKILL.md; explicitly `executes_tools: false` |
| Web mic used browser SpeechRecognition en-IN | Adopted MediaRecorder → `/api/voice/transcribe` Whisper path (PR #2) |
| Whisper blocked FastAPI loop | `asyncio.to_thread(transcribe_audio, …)` |
| Orphan `LivingCoreMesh` after ParticleOrb | Removed dead mesh + unused Sparkles import |
| Settings API unused in UI | Security panel loads/saves `local_only` via `/api/settings` |
| `llm_client.py` undocumented orphan | Marked LEGACY/unwired in module docstring |
| Layout stretch gaps on main grid | CSS `align-items: stretch`, section `min-height` |
| Missing `faster-whisper` dep pin | Added to `requirements.txt` |

## Already fixed earlier on this branch (still verified)

- ORIN approve → TaskEngine dispatch + status sync  
- Client `approved` ignored on sensitive dashboard routes  
- Keyless local Ollama provider chain  
- Capability Center no longer hardcodes approval  
- Visual Experience Engine particle core + quality tiers  

## Remains incomplete (honest)

| Item | Why not claimed fixed |
|---|---|
| Real MCP protocol client (stdio/HTTP SDK) | Status honesty only; no `tools/call` yet |
| Automation types beyond notify/obsidian/orin_task | Explicit UNSUPPORTED_ACTION |
| Live tool path ↔ `validate_tool_permission` | Desktop still uses `confirm.py`; not unified |
| Specialist agents as real workers | Still profile metadata + TaskEngine `general` |
| `llm_client.py` unification | Documented orphan; not deleted |
| Full Playwright OS E2E + Windows Live smoke | Environment limits |
| Many APIs still without dedicated UI | Wired settings; others deferred |
| JARVIS crypto salt / token legacy names | Compatibility retained |
| Vector memory / LiteLLM / LangGraph | Intentionally deferred |

## Production-ready claim

**Not claimed.** This pass makes AYAT **more connected and more honest**, with verified suite/build evidence. Full “production-ready OS” still requires Windows Live verification, MCP SDK, broader automation actions, and UI coverage for remaining APIs.

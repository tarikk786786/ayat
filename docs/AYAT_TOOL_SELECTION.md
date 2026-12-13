# AYAT — Tool Selection (2026-12-14)

Rule (directive §2.1): every integration needs why / replaces / integrates /
free-license / transitive deps / resource cost / maintenance / verification.
This audit introduces **no new runtime dependency**. Selections below are
the standing stack plus the one approved addition (ONNX VAD), gated as noted.

## Keep (already in Mark-LVIII, tested)

| Tool | Why | License | Cost | Verification |
|---|---|---|---|---|
| PyQt6 | Desktop HUD, QPainter avatar (no GPU) | GPL/commercial dual — internal/desktop use OK; check before redistribution | ~100 MB disk | `test_gui_15_pages`, startup smoke |
| faster-whisper (CTranslate2) | Local STT, language auto-detect | MIT | Model on demand 75 MB–3 GB (configurable) | `test_voice_pipeline.py` |
| sounddevice + numpy | Mic/speaker, DSP | MIT/BSD | Small | `test_voice_always_listening.py` |
| google-genai + httpx | Gemini Live/REST ladders | Apache-2.0 | Cloud free tier; user key | `test_brain_and_factory.py` |
| FastAPI + uvicorn | Dashboard/companion API+WS | MIT | ~50 MB RAM | Suite security tests |
| FastMCP 4 + mcp | Single MCP gateway | MIT | Small | `test_fastmcp_gateway.py` |
| Playwright | Browser automation | Apache-2.0 | Browsers preinstalled on this machine | `test_desktop_browser_embed.py` |
| cryptography | DPAPI/Fernet/AES-GCM secrets | BSD/Apache | Small | Security suite |
| PyInstaller | EXE packaging | GPL (bootloader exception) | Build-time only | EXE smoke (pending) |
| React 18 + R3F + Three (dashboard/web) | `/os/` surface | MIT | Build-time Node; runtime bundle | `test_web_3d_os.py` |

## Add (approved, gated) — implement in Phase 4, not in audit branch

| Tool | Why / replaces | License | Cost | Gate |
|---|---|---|---|---|
| onnxruntime + `onnx-community/silero-vad` | Replaces torch.hub VAD stub; enables ADR-005 barge-in | MIT (runtime + model) | ~15 MB wheel + ~2 MB model, download-on-demand | Recorded-audio FP test passes; default OFF |
| huggingface_hub | Fetch Silero model on demand (pinned revision) | Apache-2.0 | Small | Same gate; no auto-download at import |
| openWakeWord (pin) | Already used lazily; pinning makes installs reproducible | Apache-2.0 | ~10 MB models | Mic test; document hey_jarvis fallback until custom model trained |

## Defer (revisit with measured need)

Hermes Agent, LangGraph, Letta, LiteLLM, OmniRoute, PydanticAI, Mem0,
Hindsight service, FAISS/embeddings, Graphiti, Pipecat, Kokoro, whisper.cpp,
browser-use, SWE-agent/OpenHands/Aider, Rive — see AYAT_TECHNOLOGY_RESEARCH.md
for per-item rationale. Common reason: each either duplicates an existing
Mark subsystem (brain/scheduler/memory/pipeline) or adds an always-on
service/heavier model against the 16 GB / Iris Xe budget, with no measured
win on this hardware yet.

## Reject

- Express gateway + TS inference from AYAT-by-google (second brain, ADR-001).
- Ollama as foundation (optional provider only, ADR-008).
- Any paid/mandatory cloud service; any unlicensed code copy (ADR-002).
- Third frontend (command-center Tauri stub, ADR-004).

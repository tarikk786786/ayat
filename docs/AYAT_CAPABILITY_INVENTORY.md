# AYAT — Capability Inventory (evidence-based, 2026-12-14)

Quality: Working = executed evidence in this audit or passing repo tests.
Partial = code exists, gated/incomplete/unverified. Broken = evidence of
failure. Missing = no code. README claims are never evidence.

| Capability | Source | Implementation (file) | Quality | Deps / cost | Decision | Verification |
|---|---|---|---|---|---|---|
| Desktop live voice conversation | Mark | `main.py` JarvisLive, `core/gemini.py` | Working* | Gemini API (free tier OK); audio RAM ~200–400 MB | Preserve as one brain mode behind unified engine | Startup smoke + live mic test (pending) |
| One-shot LLM ladder + cooldown fallback | Mark | `core/gemini.py:168` | Working | httpx | Preserve | `test_brain_and_factory.py` |
| Multi-provider routing (17 specs) | Mark | `core/brain_orchestrator.py:201`, `core/conversation_engine.py` | Partial (selection≠chain mismatch known) | Provider keys optional | Improve: single authoritative router | `test_runtime_unification.py` |
| Local LLM (Ollama/OpenAI-compat) | Mark | `core/llm_client.py` | Partial | Ollama optional only — never foundation | Keep optional provider | `test_local_provider_chain` |
| Web chat streaming + cancel | Mark | `dashboard/server.py:2123` | Working | FastAPI/uvicorn | Preserve | `test_conversation_cancellation.py` |
| Personal memory JSON+lexical | Mark | `memory/memory_manager.py` | Working | ~0 (JSON) | Preserve (short-term/personal) | `test_memory_facade.py` |
| Semantic memory facade | Mark | `core/memory_facade.py` | Partial: TF-IDF over SQLite+Fernet, no embeddings | cryptography | Improve honestly: rename claims; optional embeddings later | `test_memory_facade.py` |
| STT faster-whisper | Mark+Old | `providers/stt_whisper.py` | Working/Partial | faster-whisper ~400 MB model on demand | Preserve, download-on-demand | `test_voice_pipeline.py` |
| TTS chain (VEXYL/Sarvam/Azure/Edge/OpenAI/SAPI) | Mark | `core/voice_pipeline.py`, `core/voice_router.py` | Partial (host-gated NO_TTS_ENGINE) | Free tiers; Edge free | Preserve; Hinglish/Urdu contract on web router | `test_voice_language_contract.py` |
| Wake word openWakeWord | Mark | `core/wake_word.py` | Partial (hey_jarvis fallback; pkg missing from requirements) | openWakeWord + ONNX ~10 MB | Improve: pin dep, ship "Hey Ayat" model or document fallback | Mic test pending |
| EchoGuard | Mark+Old | `core/echo.py:116` | Working | numpy | Preserve | `test_voice_always_listening.py` |
| Silero VAD (ONNX) | Old (unique) | old `providers/vad_silero.py` (151 L) | Broken tuning (96.2% synthetic FP) | onnxruntime + model ~2 MB | **Port improved**: median n=6, thr 0.65, min_frames 5, default OFF | Recorded-audio FP validation (pending) |
| Barge-in state machine | Old+Skill spec | old `main.py:654` IDLE→…→INTERRUPTING | Partial (Mark: cooperative cancel only) | — | Port into unified engine; skill tuning as spec | Bench + hardware test |
| 7 agents NOVA/ORIN/VESK/LUMA/KIRA/DASH/LOOP | Mark | `core/orin_control_plane.py` → 5 profiles in `agents/*.md` | Partial (LUMA/LOOP fallback) | — | Improve: give LUMA/LOOP real profiles or drop labels | `test_orin_approval_and_runtime_link` |
| TaskEngine durable tasks | Mark | `core/tasks/`, `core/autonomous_runtime.py` | Working | SQLite | Preserve (single scheduler) | `test_prompt4_workflows.py` |
| Routines/reminders/quiet hours | Mark | `core/routines/engine.py`, `actions/reminder.py`, `actions/routines.py` | Working | — | Preserve | `test_prompt4_workflows.py` |
| Tool registry (20 actions) | Mark | `core/action_loader.py`, `actions/*.py` TOOL dicts | Working | Playwright/pyautogui per-tool | Preserve; add schema/permission metadata per tool | `test_ayat_suite.py` |
| Browser/computer control | Mark | `actions/browser_control.py`, `computer_control.py`, `core/screenact.py` | Partial | Playwright browsers preinstalled | Preserve behind permission broker | `test_desktop_browser_embed.py` |
| Memory/task SQLite stores | Mark | `memory/ayat_os.db` (872 KB) | Working | — | Preserve; backup/restore exists | `test_prompt5_production.py` |
| PyQt6 HUD (15 pages) | Mark | `gui/window.py` (3,476 L), `gui/pages.py` | Working | PyQt6 | Preserve as desktop surface **or** retire if web wins (decision §7 audit) | `test_gui_15_pages` |
| Web OS React+R3F `/os/` | Mark | `dashboard/web/`, `AyatCore3D.tsx` | Working (build claimed) | Node build; runtime ~bundle | Preserve if web wins; else keep API | `test_web_3d_os.py` (Playwright external) |
| Command-center Tauri shell | Mark | `command-center/frontend/src` (3 files) | Missing (stub) | Tauri toolchain | Remove or finish — no third frontend | Build check |
| Companion portrait (Qt) | Mark | `gui/companion_portrait.py` | Working | PyQt6 QPainter | Preserve | `test_companion_portrait.py` |
| Expressive SVG portrait + emotion engine | New | new `src/components/CompanionPortrait.tsx`, `emotionExpressionEngine.ts` | Working (web) | — | Clean-room re-implement in chosen shell (license §6 audit) | Visual check |
| 3D orb / VXE core | New+Mark | new `VxeCore3D.tsx` (vanilla Three, SwiftShader fallback); Mark `dashboard/web` R3F | Partial both | Three.js; Iris Xe software GL risk | One orb only; keep 2D canvas fallback for old PC/TV | FPS on target HW |
| FastMCP gateway + MCP clients | Mark | `core/mcp/gateway.py`, `client_manager.py` | Working/Partial | fastmcp, mcp | Preserve (single gateway) | `test_fastmcp_gateway.py` |
| Plugins (3 shipped) | Mark | `plugins/*.py`, `core/plugin_loader.py` | Partial | per-plugin | Preserve; catalog honesty | `test_plugin_catalog.py` |
| Permission broker + confirm tokens | Mark | `core/permission_broker.py`, `core/confirm.py` | Working | SQLite | Preserve (single authority) | `test_foundation_events_permissions.py` |
| Secret store DPAPI | Mark | `core/secretstore.py` | Working (fail-closed) | cryptography/pywin32 | Preserve | `test_dashboard_security_and_session_gates` |
| Dashboard auth PIN/pairing/AES-GCM | Mark | `dashboard/server.py` header | Working | cryptography, qrcode | Preserve; localhost bind stays | Suite PASS |
| Capability factory / self-engineering | Mark | `core/self_engineering.py` (AST scan, 3-mode gate) | Partial | — | Preserve suggest-only default | `test_self_engineering_and_research.py` |
| LOOP self-improvement | Mark (label) | `core/evolve/` reporting | Partial | — | Keep gated; no live self-modify | `test_ayat_evolve` |
| Phone companion (QR pairing) | Mark | `dashboard/server.py`, `core/phonegate.py` | Partial | LAN only | Preserve; never public-internet | Manual LAN test pending |
| Windows EXE packaging | Mark | `AYAT.spec`, `ayat_launcher.py`, `packaging/` | Partial (EXE smoke pending) | PyInstaller | Improve: interactive smoke before release claim | Manual run pending |
| 92-phase tracker UI | New | new `src/data/phases92.ts`, PhaseTracker screen | Working (data) | — | Recovered as `docs/AYAT_92_CAPABILITY_ROADMAP.md`; UI only if web shell wins | Count check 92/92 ✓ |
| Skills library (26 declarative) | New | new `.agents/skills/ayat-*/SKILL.md` | Partial (no runner) | — | Import as docs after license decision; wire spec.json runner if adopted | — |
| Express gateway + Python daemon (new) | New | new `server.ts`, `ayat_runtime/daemon.py` | Partial (two brains) | Bun/Node + Python | **Do not adopt** — duplicate brain violates directive §4 | — |

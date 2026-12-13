# AYAT — Master Fix & Improvement Backlog

Statuses: `DISCOVERED` | `NEEDS FIX` | `MISSING` | `IN PROGRESS` | `IMPLEMENTED` | `TESTED` | `VERIFIED`

| # | Area | Status | Notes & Evidence |
|---|---|---|---|
| 1 | Camera & Visual Intelligence | `TESTED` | `core/perception_engine.py` adds OpenCV face/frame capture, privacy consent (`403 PERMISSION_DENIED`), latency tracking, `test_perception_engine.py`. Heavyweight YOLO/MediaPipe optional on CPU-only host. |
| 2 | Human Conversation Intelligence | `TESTED` | `core/audio_intelligence.py`, `core/voice_pipeline.py`, `core/voice_router.py`; `faster-whisper` / `pyannote.audio` optional (`NOT_INSTALLED` honestly reported). |
| 3 | Cross-Modal Speaker Intelligence | `TESTED` | `associate_speakers()` correlates audio turns + mouth motion with `UNCERTAIN`/`UNKNOWN` fallback & consent-only enrollment. |
| 4 | AYAT Brain & Hermes Integration | `VERIFIED` | `core/brain_orchestrator.py` + `core/conversation_engine.py` multi-provider failover (Groq/OpenRouter/NVIDIA/DeepSeek/HF/AIMLAPI/Gemini), `core/event_bus.py`, `core/capability_adapter.py`. |
| 5 | Voice, Personality & Voice Lab | `VERIFIED` | Fixed hardcoded `en-IN` in `ConversationPanel.tsx`, female-only Gemini/SAPI guards, VEXYL `Divya`/`Zainab` routing (never `formal`), interactive `VoiceLab.tsx`. |
| 6 | Dashboard, Command Palette & Desktop OS | `VERIFIED` | `App.tsx`, `FloatingWindow.tsx`, `Ctrl+K` Command Palette, Dark/Light theme switcher, `0px` desktop & mobile overflow in `test_web_3d_os.py`. |
| 7 | Backend, Migrations & Connectors | `VERIFIED` | `core/migrations.py` (`0001`–`0007`), `core/connector_ecosystem.py`, `core/permission_broker.py`, `Dockerfile`, `docker-compose.yml`. |
| 8 | Security & Privacy | `VERIFIED` | Auth tokens, `PERMISSION_DENIED` / `APPROVAL_REQUIRED` / `CONSENT_REQUIRED` HTTP 403 gates, masked connector secrets, retention purge. |
| 9 | Branding & Repository Hygiene | `VERIFIED` | `test_branding_audit` in `test_ayat_suite.py`; `AYAT — Created by Tarik Islam`. |
| 10 | GitHub Actions CI & E2E Tests | `TESTED` | `.github/workflows/ayat-ci.yml` created + 10 local Playwright & Python verification suites passing. |

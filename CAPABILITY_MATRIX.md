# CAPABILITY MATRIX — AYAT × Mark-LVIII

Canonical status summary across all integrated subsystems. Detailed feature breakdown: [docs/UNIFIED_FEATURE_MATRIX.md](docs/UNIFIED_FEATURE_MATRIX.md).

| Subsystem | Status | Implementation Anchors | Honest Scope / Constraints |
|---|---|---|---|
| **Unified AI Brain & Multi-Provider Routing** | **Implemented** | `core/brain_orchestrator.py`, `core/conversation_engine.py` | Live cloud replies depend on valid configured API keys (`429` observed when Gemini free quota exhausted); local runtimes (`Ollama`, `LM Studio`, `llama.cpp`, `vLLM`) probe with 0.6s timeout. |
| **Voice Intelligence & Hinglish/Urdu Contract** | **Implemented (Contract) / Partial (Local TTS Hardware)** | `core/voice_router.py`, `core/voice_pipeline.py`, `ConversationPanel.tsx` | Spoken contract strictly enforces Hinglish + Urdu only. Host without `hi-IN`/`ur-IN` female SAPI packs, `edge-tts`, or running `VEXYL-TTS` honestly returns `NO_TTS_ENGINE`. |
| **Cooperative Cancellation & Barge-In** | **Implemented** | `dashboard/server.py`, `core/conversation_engine.py`, `ConversationPanel.tsx` | Cooperative boundary cancellation + client `AbortController` + stream cleanup; blocking third-party HTTP calls already in flight cannot be forcibly killed mid-socket. |
| **Companion Personality, Emotion & VXE** | **Implemented** | `core/emotion_engine.py`, `AyatCore3D.tsx`, `ModestCompanionPortrait.tsx`, `SupportOrb.tsx` | Procedural/R3F lip-sync approximation; true viseme sync deferred until TTS engine supplies frame timings. |
| **Unified 9-Layer Memory** | **Implemented** | `core/memory_facade.py`, `memory/memory_manager.py`, `core/migrations.py` | SQLite + TF-IDF semantic retrieval + Fernet encryption + conflict/duplicate detection. |
| **Agents, Skills, Plugins & FastMCP** | **Implemented** | `core/orin_control_plane.py`, `core/plugin_catalog.py`, `core/mcp/` | Verified with stdio/HTTP `ayat-echo` MCP server and live plugin discovery (`3 active`). |
| **Computer Use & Desktop Automation** | **Implemented** | `actions/computer_control.py`, `window_control.py`, `browser_control.py`, `core/desktop_services.py` | Gated by `permission_broker` & destructive regex checks; `window_control` `focus` requires interactive foreground privilege on Windows. |
| **Unified Integration Hub** | **Implemented (Gateway & Probes)** | `core/integrations/*`, `IntegrationsPanel.tsx`, `plugins/activepieces_gateway.py` | External SaaS OAuth requires running Activepieces/Nango/Composio/OpenConnector service + user credentials. |
| **Self-Engineering & Weekly Research** | **Implemented** | `core/self_engineering.py`, `core/evolve/*`, `core/ayat_intelligence.py` | 3-mode gate (`suggest_only`, `sandbox_branch`, `approved_execute`); weekly research digest never auto-installs discovered code. |
| **Desktop PyQt6 HUD & Web OS + Packaging** | **Implemented (CI/Packaging Static)** | `ui.py`, `gui/window.py`, `gui/pages.py`, `gui/ops_pages.py`, `dashboard/web/`, `packaging/` | Headless PyQt6 offscreen boot & Vite Web OS verified; PyInstaller `AYAT.exe` build & `qtwebview2` embed await interactive Windows packaging run. |

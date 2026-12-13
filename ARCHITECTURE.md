# ARCHITECTURE — AYAT × Mark-LVIII

Authoritative system architecture for the unified **AYAT** personal AI operating environment running inside **Mark-LVIII** (`integration/ayat-mark-lviii-jarvis`).
Deep reference: [docs/AYAT_MARK_VIII_MASTER_ARCHITECTURE.md](docs/AYAT_MARK_VIII_MASTER_ARCHITECTURE.md) and [docs/UNIFIED_MODULE_MAP.md](docs/UNIFIED_MODULE_MAP.md).

## Logical Runtime Architecture

```
  [PyQt6 Desktop HUD: main.py / ui.py / gui/]      [React 18 + R3F Web OS: dashboard/web -> static/os/]
                        \                                        /
                         +---> [FastAPI Gateway: dashboard/server.py] <---+
                                     |           |            |
                     +---------------+           |            +----------------+
                     v                           v                             v
         [Event Bus: core/event_bus.py]  [Brain & Conversation]      [Permission Broker]
                                         core/brain_orchestrator.py   core/permission_broker.py
                                         core/conversation_engine.py
                                         |           |            |
                     +-------------------+           |            +-------------------+
                     v                               v                                v
          [Voice & Companion]               [9-Layer Memory]             [ORIN / MCP / Integrations]
          core/voice_router.py              core/memory_facade.py        core/orin_control_plane.py
          core/voice_pipeline.py            memory/memory_manager.py     core/autonomous_runtime.py
          core/emotion_engine.py                                         core/proactive.py / mcp/
          core/human_voice/                                              core/skill_registry.py
                                                                         core/plugin_catalog.py
                                                                         actions/* & plugins/*
```

## Non-Negotiable Architecture Invariants

1. **One Brain**: Desktop, Web OS, voice, and automation talk through `dashboard/server.py` + `core/brain_orchestrator.py` + `core/conversation_engine.py`.
2. **Spoken-Language Contract**: Hinglish and Urdu only (`core/voice_router.py`, `core/voice_pipeline.py`). Hindi-only / English-only fail closed (`UNSUPPORTED_SPOKEN_LANGUAGE`); never fall back silently to unrelated SAPI or Azure Swara voices.
3. **Fail-Closed Permissions & Honesty**: Secrets remain encrypted via `core/secretstore.py`; unconfigured integrations/MCP/WebView2 report `DISABLED` / `DISCONNECTED` / `NO_TTS_ENGINE` / `INSTALL_REQUIRED` honestly.
4. **3-Mode Self-Engineering**: `core/self_engineering.py` separates `suggest_only`, `sandbox_branch`, and `approved_execute`.

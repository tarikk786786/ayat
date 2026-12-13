# INTEGRATION MAP — AYAT × Mark-LVIII

Canonical component wiring map across recovered AYAT branches and Mark-LVIII modules.
Detailed component tables: [docs/AYAT_INTEGRATION_MAPPING.md](docs/AYAT_INTEGRATION_MAPPING.md), [docs/AYAT_RECOVERED_WORK_INVENTORY.md](docs/AYAT_RECOVERED_WORK_INVENTORY.md), and [docs/AYAT_REFERENCE_INTEGRATION_MAP.md](docs/AYAT_REFERENCE_INTEGRATION_MAP.md).

## Primary Subsystem Connections

- **API Gateway ↔ Brain & Cancel**: `dashboard/server.py` (`/api/chat`, `/api/chat/cancel`, `/api/brain/*`) → `core/conversation_engine.py` (`threading.Event` cancel propagation) & `core/brain_orchestrator.py`.
- **Unified Event Bus ↔ Real-Time WebSockets & Logs**: `core/event_bus.py` (`subscribe` / `publish`) → `DashboardServer` (`/ws` WebSocket push + `/api/events/stream` SSE + unified `/api/logs`) ↔ `dashboard/web/src/App.tsx` live WebSocket client.
- **Islamic Knowledge ↔ UI Panel**: `dashboard/server.py` (`/api/islamic`) → `core/islamic_knowledge.py` (`VERIFIED_ENTRIES`, `approx_hijri_date`, `qibla_bearing`, `approx_prayer_times`) ↔ `OperationalPanels.tsx` (`IslamicKnowledgePanel`).
- **Voice Engine ↔ Frontend Audio/VAD**: `ConversationPanel.tsx` (`MediaRecorder` + `turnGenerationRef` + `AbortController`) ↔ `/api/voice/transcribe`, `/api/voice/synthesize` → `core/voice_pipeline.py` & `core/voice_router.py`.
- **Companion & VXE ↔ Desktop & Web**: `core/emotion_engine.py` ↔ `AyatCore3D.tsx`, `ModestCompanionPortrait.tsx`, `SupportOrb.tsx`, `MotionShell.tsx`, `gui/companion_portrait.py`, `gui/support_orb.py`.
- **Unified Memory ↔ Prompt & Facade**: `core/memory_facade.py` (9 layers + TF-IDF semantic index + Fernet encryption) ↔ `core/migrations.py` (SQLite `memory/ayat_os.db`) ↔ `core/prompt_context.py`.
- **ORIN, Skills, Plugins & FastMCP**: `core/orin_control_plane.py` (`agent_presence_board`), `core/skill_registry.py`, `core/plugin_catalog.py` (`plugins/companion_checkin.py`, `plugins/jarvis_status.py`, `plugins/activepieces_gateway.py`), `core/mcp/` ↔ `/api/agents`, `/api/tasks`, `/api/plugins*`, `/api/mcp*`.
- **Computer Use & Safety**: `actions/computer_control.py`, `actions/window_control.py`, `actions/browser_control.py`, `core/desktop_services.py` ↔ `core/permission_broker.py` & `core/event_bus.py`.
- **External Integrations**: `core/integrations/*` (Activepieces primary + Composio/Nango/OpenConnector registry) ↔ `/api/integrations*` & `IntegrationsPanel.tsx`.
- **Self-Engineering, Self-Healing & Project Index**: `core/project_index.py` (`refresh_project_index`, `query_project_index`), `core/self_engineering.py` (`scan_repository`, `audit_unused_imports`, `security_audit`, `runtime_performance_snapshot`, `diagnose_and_heal`), & `core/evolve/*` ↔ `/api/intelligence/*` & `/api/evolve/*`.

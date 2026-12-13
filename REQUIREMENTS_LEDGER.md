# REQUIREMENTS LEDGER — AYAT × Mark-LVIII

Authoritative completion index for the AYAT × Mark-LVIII integration (`integration/ayat-mark-lviii-jarvis`).
Detailed historical requirements: [docs/AYAT_REQUIREMENTS_LEDGER.md](docs/AYAT_REQUIREMENTS_LEDGER.md).

| Req ID | Milestone | Requirement Summary | Status | Evidence |
|---|---|---|---|---|
| **R1** | M0–M1 | Recover all AYAT branches, PRs, shared agent rules, docs, and inventory without losing prior work | **DONE** | `a24b88a`, [docs/AYAT_RECOVERED_WORK_INVENTORY.md](docs/AYAT_RECOVERED_WORK_INVENTORY.md) |
| **R2** | M2 | Unify event bus, persistent permission broker, schema migrations, and automation validation | **DONE** | `c455ec8`, `tools/test_foundation_events_permissions.py` |
| **R3** | M3 | One unified AI brain across desktop/web/voice with multi-provider routing & cooperative `/api/chat/cancel` | **DONE** | `2cdbb21`, `tools/test_brain_and_factory.py`, `tools/test_conversation_cancellation.py` |
| **R4** | M4 | Strict Hinglish/Urdu spoken-language contract, barge-in cancellation, and honest `NO_TTS_ENGINE` reporting | **DONE (Host Audio Gated)** | `25d7be1`, `tools/test_voice_language_contract.py`, `tools/test_voice_pipeline.py` |
| **R5** | M5 | Companion personality, emotion states, VXE visibility/ECO/reduced-motion stages, 2D/3D portrait & orb | **DONE** | `d0aafee`, `tools/test_companion_portrait.py`, `tools/test_web_3d_os.py` |
| **R6** | M6 | Unified memory facade: SQLite + TF-IDF token-cosine retrieval across personal/episodic/semantic/task/tool/knowledge/short-term layers ("9-layer" in milestone notes = hit-source layers, **not** embeddings/vector DB — `status()` reports `local-tfidf-sqlite`), encryption, conflict/duplicate checks, export | **DONE** | `c312acb`, `tools/test_memory_facade.py` |
| **R7** | M7 | Unified ORIN presence board, plugin catalog, capability lifecycle, and FastMCP 4 gateway | **DONE** | `4ba8615`, `tools/test_fastmcp_gateway.py`, `tools/test_plugin_catalog.py` |
| **R8** | M8 | Permission-gated computer control, window/browser automation, terminal destructive gate & WebView probe | **DONE (Windows Focus OS-Limited)** | `ee6dc79`, `tools/test_desktop_command_center.py` |
| **R9** | M9 | Activepieces + multi-provider external integration hub with fail-closed approvals | **DONE** | `b121aac`, `tools/test_activepieces_gateway.py`, `tools/test_integration_providers.py` |
| **R10** | M10–M11 | Repository AST scanner, dead-import/security audit, 3-mode safety gate, performance snapshot & weekly research digest | **DONE** | `89dd092`, `tools/test_self_engineering_and_research.py` |
| **R11** | M12 | Dual-surface 32-page PyQt6 desktop HUD, Web OS (`CommandCenter`, `OrganisationOffice`, `OperationalPanels`), and Windows EXE specs | **DONE (EXE Smoke Pending CI/Host)** | `4170d92`, `tools/test_desktop_startup.py`, `tools/test_ayat_complete_os.py` |
| **R12** | M13–M14 | End-to-end verification, verification matrix, rollback guide, changelog, and agent ledger | **DONE** | `e389253`, `e359b99` |
| **R13** | Prompt 3 | Zero missing FE/BE routes (92/92 matched), live `/ws <- event_bus`, unified `/api/logs`, incremental project index & self-heal | **DONE** | `cf520ec`, `tools/test_runtime_unification.py` |
| **R14** | Prompt 4 | Persistent checkpointed `autonomous_workflows` (v11), `resource_guard()`, `stage_sandbox_patch_workflow()`, quiet-hours proactive engine, & Workflows A–F | **DONE** | `tools/test_prompt4_workflows.py` |

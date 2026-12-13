# Changelog

## v2.1 — Autonomous Engine, Self-Improvement Sandbox & Runtime Unification
- Unified all `92` frontend API routes to registered FastAPI handlers (`GET /api/islamic`, `/api/events/stream`, unified `/api/logs`, real-time `/ws <- event_bus`).
- Added `core/project_index.py` (incremental `(mtime_ns, size)` index), `core/autonomous_runtime.py` (SQLite migration 11 checkpointed `autonomous_workflows` + `resource_guard()`), `core/proactive.py` (quiet-hours proactive signals), `stage_sandbox_patch_workflow()`, and `select_resilient_provider()`.
- Verified via `tools/test_runtime_unification.py`, `tools/test_desktop_startup.py`, `tools/test_self_engineering_and_research.py`, and Workflows A–F (`tools/test_prompt4_workflows.py`).

## v2.0 — Complete AYAT × Mark-LVIII Integration (`integration/ayat-mark-lviii-jarvis`)
- See [docs/CHANGELOG.md](docs/CHANGELOG.md) for full M0–M14 commit breakdown and [docs/TEST_AND_VERIFICATION_MATRIX.md](docs/TEST_AND_VERIFICATION_MATRIX.md) for verified test evidence.
- Unified AYAT intelligence core (`core/brain_orchestrator.py`, `core/conversation_engine.py`, `core/event_bus.py`, `core/permission_broker.py`), Hinglish/Urdu voice contract + barge-in cancellation, 9-layer memory facade, ORIN presence & plugin catalog, FastMCP 4 gateway, computer-use permission/audit hooks, Activepieces + multi-provider integration hub, AST self-engineering + security/performance diagnostics, continuous research digest, dual-surface 32-page PyQt6 HUD + Web OS, and Windows packaging workflows.

## v1.1 — Universal capability access and permissions
- Added `capability-access-and-permission-broker` skill.
- Added device/tool/account capability inventory and permission architecture.
- Added precise/approximate location, camera, microphone, screen, file, browser, hardware, network and connector requirements.
- Added central permission broker, revocation, audit, graceful fallback and Capability Centre requirements.
- Updated the Antigravity bootstrap and master prompt.
- Clarified that broad capability discovery is supported, but OS/provider permissions cannot be bypassed or silently granted.

## v1.0
- Initial reusable project analysis, architecture adaptation, implementation and verification skill pack.

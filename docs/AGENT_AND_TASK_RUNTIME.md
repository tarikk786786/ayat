# Agent and Task Runtime (`core/orin_control_plane.py` & `core/tasks/`)

## 1. Unified Policy + Execution Architecture
- **Single Policy & Presence Plane (`core/orin_control_plane.py`):**
  - Coordinates `ORIN` (Coordinator) and 6 specialists (`NOVA`, `VESK`, `LUMA`, `KIRA`, `DASH`, `LOOP`), mapped explicitly to `agents/*.md` profiles via `task_engine_profile_for()`.
  - Enforces 4-level `AutonomyPolicyEngine` (`0 Observe`, `1 Routine`, `2 Controlled`, `3 Sensitive` — unknown actions fail closed at level 3).
  - Derives live `agent_presence_board()` honestly from persisted task state (`working`, `waiting`, `completed`, `idle`, `blocked`, `error`).
- **Single Checkpointed Task Executor (`core/tasks/engine.py`):**
  - Authorized ORIN tasks dispatch through `dispatch_to_task_engine()` into the singleton `TaskEngine` (`core/tasks/desktop.ensure()`).
  - Status updates sync back to `ayat_os.db` via `sync_task_runtime_status()`.
- **Self-Improving Specialist Supervisor (`core/ayat_intelligence.py`):**
  - Progressive skill/tool selection across 11 domain focus profiles and staged `SKILL.md` draft validation.

# Self-Engineering System (Part I)

## Architecture

AYAT × Mark-LVIII combines code-safety tooling (`core/code_checks.py`), specialist planning & skill drafting (`core/ayat_intelligence.py`), and AST repository inspection (`core/self_engineering.py`):

- `core/self_engineering.py`:
  - `scan_repository()`: Parses `core/`, `actions/`, `plugins/`, `providers/`, `memory/`, `gui/`, and `dashboard/` Python modules via `ast` to build an internal import dependency graph and report `syntax_errors`, `broken_imports`, `duplicate_stems`, and `disconnected_core_modules`.
  - `plan_or_execute_improvement()`: Enforces the three self-improvement safety modes (`suggest_only`, `sandbox_branch`, `approved_execute`), blocks protected secret/env/git targets (`BLOCKED_PROTECTED_PATH`), refuses unapproved execution (`APPROVAL_REQUIRED`), and publishes `self_engineering.*` events to `core/event_bus.py`.
- `core/code_checks.py`: Stack/guide detection, `.gitignore` + secret-file protection, Python/JSON/TOML/JS syntax validation, safe isolated import checks, and before/after regression comparison.
- `core/ayat_intelligence.py`: Multi-specialist planner (`plan_task_execution`), fail-closed skill drafting (`draft_learned_skill`, `promote_skill_draft`), and API routes (`/api/intelligence/plan`, `/api/intelligence/learn`, `/api/intelligence/scan`, `/api/intelligence/improve`).

## Safety Contract

- Unrestricted self-modification and direct production deployment without explicit approval are blocked.
- Browser/API callers via `/api/intelligence/improve` always execute with `approved=False`, returning `SUGGESTION_ONLY`, `SANDBOX_BRANCH_PLAN`, or `APPROVAL_REQUIRED`.

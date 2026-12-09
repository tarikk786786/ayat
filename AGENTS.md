# AYAT × Mark-LVIII — Shared Coding-Agent Contract

**Canonical AYAT Repository:** `https://github.com/tarikk786786/ayat` (`main` branch) · **Creator:** Tarik Islam  
**Upstream Base:** `https://github.com/FatihMakes/Mark-LVIII` (CC BY-NC 4.0 — preserve `LICENSE` and attribution)  
**Product Identity:** AYAT — Personal AI Companion (*"Your world, understood."*) operating inside the upgraded Mark-LVIII Jarvis architecture. AYAT is separate from DAZY.

This file is the single source of truth for repository-wide coding-agent rules. Antigravity/Gemini, Cursor, Claude Code, Codex, Copilot, the built-in dev agent (`actions/dev_agent.py`), and human contributors must read it first. Tool-specific instruction files (`CLAUDE.md`, `GEMINI.md`, `ANTIGRAVITY_START_HERE.md`, `.cursor/rules/ayat-project.mdc`) link here rather than maintaining competing copies.

## Mandatory Read Order

1. This file (`AGENTS.md`).
2. `docs/AYAT_PROJECT_BIBLE.md` and `docs/AYAT_REQUIREMENTS_LEDGER.md`.
3. `docs/AYAT_MARK_VIII_MASTER_ARCHITECTURE.md`, `docs/AYAT_RECOVERED_WORK_INVENTORY.md`, `docs/UNIFIED_FEATURE_MATRIX.md`, and relevant subsystem docs under `docs/`.
4. `docs/AGENT_HANDOFF_PROTOCOL.md` and `docs/agent-ledger.md` before editing.
5. Relevant `.agents/skills/*/SKILL.md` files (including `.agents/skills/ayat-agentic-os-frontend/SKILL.md` for dashboard/frontend work).
6. Existing tests, callers, interfaces, and git history for every target module.

Do not assume documentation is current: verify it against executable code and tests. Record contradictions as findings; do not invent implementation status.

## Shared Understanding and Cross-Agent Handoff

- Before editing, inspect `git status`, all remote branches, open PRs, recent commits, and `docs/agent-ledger.md`.
- Treat all pushed commits and open PRs from other agents as active work; integrate rather than overwrite or discard.
- Never overwrite, reset, force-push, amend, or silently revert another agent's work.
- Append a factual entry to `docs/agent-ledger.md` after each milestone with branch, base/head SHA, scope, changed paths, actual commands run, pass/fail/not-run results, known gaps, and next action.
- Never claim tests, builds, hardware checks, or deployments passed unless they actually ran and exited 0.

## Runtime & Threading Invariants (Desktop PyQt6 + Backend)

- `main.py` runs the voice session on an asyncio event loop in a background thread. The desktop window (`gui/` package, built by `ui.py`) lives on the **Qt main thread**.
- There is exactly **one** `QApplication` (`PyQt6`), created by `ui.py`.
- Tools (`actions/*.py`, `plugins/*.py`) run on **worker threads**, never on the Qt main thread.
- Code in `actions/` and `plugins/` must **never create or touch a Qt widget** (`QApplication`, `QWidget`, `QMainWindow`, `QDialog`, `QThread`). Communicate with the GUI exclusively via thread-safe methods on `player` (`JarvisUI`):
  - `player.write_log("text")`
  - `player.show_content(title, text)`
  - `player.show_quiz(topic, questions, grade=None)`
  - `player.show_review(title, summary, findings)`
  - `player.show_video(path_or_url, title)`
- Do **not** launch a separate GUI subprocess to work around Qt thread safety.
- Long-running background work belongs in the unified task runtime (`core/orin_control_plane.py` + `core/tasks/`), not synchronous plugin calls.

## Plugins Contract

A plugin is a single file `plugins/<name>.py` (no leading underscore) exposing:
- `PLUGIN = {"name": ..., "description": ..., "parameters": {"type": "OBJECT", ...}}`
- `def run(parameters: dict, player=None, session_memory=None) -> str`
  - Return a short string (the assistant speaks it), never raise, return within a few seconds (offload slow work to `threading.Thread` + `player`), and treat `player` as possibly `None`.
- Helper modules may use a leading underscore (`plugins/_helper.py`).

## Unified Subsystems (No Parallel Silos)

- **One Brain & Model Router:** Use `core.brain_orchestrator` / `core.gemini` / `core.conversation_engine` rather than creating competing LLM gateways. Handle timeouts, cooldowns, missing keys, and `None` responses gracefully.
- **One Memory System:** Use `core.memory_facade` (wrapping `memory/memory_manager.py` and `core/ayat_store.py`) rather than creating competing memory databases.
- **One Event Bus:** Use `core.event_bus` for structured runtime events across brain, voice, agents, tools, MCP, memory, computer control, and UI.
- **One Permission & Security Gate:** Preserve fail-closed approvals, `core.permission_broker`, `core.mcp.gateway` (`AyatGatewayMiddleware`), secret redaction, and `memory/config_manager.py` (`config/api_keys.json` must never be written directly or committed).
- **Voice Spoken-Language Contract:** Supported spoken interaction modes are **Hinglish and Urdu**. Preserve strict language routing, female voice identity, cooperative cancellation, and resource cleanup.
- **Hardware & Motion Honesty:** Respect reduced-motion, ECO, hidden-tab throttling, and CPU-only fallbacks. Never claim hardware mic/speaker or GPU verification without actually running it.

## GUI (`gui/`) & Web Frontend (`dashboard/web/`)

- Desktop widgets live in `gui/` (`window.py`, `widgets.py`, `overlays.py`, `providers_panel.py`, `hud.py`, `pages.py`, `ops_pages.py`, `companion_portrait.py`, `support_orb.py`, `motion_fx.py`) with `ui.py` holding `JarvisUI` signals and palette tokens in `gui/theme.py` (`#103B36`, `#C5A46D`, `#F7F2E7`, `#171A1E`).
- Web OS lives in `dashboard/web/` (built into `dashboard/static/os/` via `npm run build`), governed by `.agents/skills/ayat-agentic-os-frontend/SKILL.md`.
- Keep to `requirements.txt` and `dashboard/web/package.json` unless a dependency is vetted, licensed, and tested.

## Verification & Safety

- Never send child process output to `DEVNULL` without logging, and never claim success without checking actual outcomes.
- Never commit `.env`, `config/api_keys.json`, tokens, private keys, or local DBs.
- Run `python -m compileall`, `tools/test_ayat_suite.py`, relevant focused tests, `npm run build` (when web files change), and `tools/verify_push_ready.py` before pushing. Never force-push or auto-merge to upstream without explicit authorization.

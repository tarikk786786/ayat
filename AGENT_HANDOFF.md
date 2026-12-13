# AGENT HANDOFF — AYAT × Mark-LVIII

Shared entry point for Antigravity, Cursor, Claude Code, and GitHub coding agents working on `Mark-LVIII`.
Mandatory protocol & full chronological log: [AGENTS.md](AGENTS.md), [docs/AGENT_HANDOFF_PROTOCOL.md](docs/AGENT_HANDOFF_PROTOCOL.md), and [docs/agent-ledger.md](docs/agent-ledger.md).

## Current Authoritative State

- **Active Integration Branch**: `integration/ayat-mark-lviii-jarvis`
- **Upstream Host (`origin`)**: `https://github.com/FatihMakes/Mark-LVIII.git` (**do not push without explicit permission**)
- **User Source/Fork (`ayat`)**: `https://github.com/tarikk786786/ayat.git`
- **Python Environment**: `.venv\Scripts\python.exe` (Python 3.12.13 + PyQt6 + FastAPI + FastMCP + Playwright)
- **Web OS Build**: `npm --prefix dashboard/web run build` -> outputs static bundle into `dashboard/static/os/`

## Handoff Checklist for Next Coding Agent

1. Read [AGENTS.md](AGENTS.md) and the tail of [docs/agent-ledger.md](docs/agent-ledger.md) before modifying files.
2. Preserve strict contracts: Hinglish/Urdu spoken language gate, honest status reporting (`NO_TTS_ENGINE` / `DISCONNECTED` / `DISABLED`), PyQt6 as single Qt binding, zero npm bloat.
3. Run `.venv\Scripts\python.exe tools\verify_push_ready.py` and relevant module/Playwright tests before committing.
4. Never push to `origin/main` and never `--force` push.

# Antigravity / Gemini Master Entry Point

You are working inside the unified AYAT × Mark-LVIII repository, not a fresh project.

## Mandatory First Actions
1. Read `AGENTS.md` and `docs/AGENT_HANDOFF_PROTOCOL.md`.
2. Read `docs/AYAT_PROJECT_BIBLE.md`, `docs/AYAT_REQUIREMENTS_LEDGER.md`, `docs/AYAT_RECOVERED_WORK_INVENTORY.md`, `docs/AYAT_MARK_VIII_MASTER_ARCHITECTURE.md`, and `docs/AYAT_OPEN_SOURCE_UPGRADE_RESEARCH.md`.
3. Read relevant skills under `.agents/skills/*/SKILL.md` (especially `.agents/skills/ayat-agentic-os-frontend/SKILL.md` before any dashboard/frontend work) and `PROJECT_KIT/*`.
4. Inspect `git status`, all remote branches, open PRs, recent commits, and `docs/agent-ledger.md`.
5. Map the actual runtime, callers, interfaces, and tests before editing. Treat docs as guidance; verify against executable code.

## Execution Rules
- Reuse and unify existing modules; do not create parallel brains, registries, event buses, memories, voice pipelines, or disconnected dashboards.
- Preserve all prior work across branches and coding agents (`cursor/*`, `fix/*`, `pr/*`); integrate safely on a dedicated branch.
- Work in small, testable milestones. Vet external repositories/tools for licence, maintenance, hardware footprint, and security before adopting.
- Preserve product contracts: AYAT identity (separate from DAZY), FatihMakes/Mark-LVIII CC BY-NC 4.0 attribution (`LICENSE`), Hinglish and Urdu spoken-language contract, fail-closed security/approvals, and secrets hygiene.
- Run real tests and builds (`tools/test_ayat_suite.py`, focused unit/integration tests, `npm run build`). Mark unavailable hardware/key checks honestly as `NOT RUN` or `BLOCKED`.
- Append a factual entry to `docs/agent-ledger.md` and commit logically on an authorized branch. Never force-push or push to upstream without permission.

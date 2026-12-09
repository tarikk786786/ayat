# Antigravity / Gemini master entry point

You are working inside the shared AYAT repository, not a fresh project.

## Mandatory first actions
1. Read `AGENTS.md` and `docs/AGENT_HANDOFF_PROTOCOL.md`.
2. Read `docs/AYAT_PROJECT_BIBLE.md`, `docs/AYAT_REQUIREMENTS_LEDGER.md`, `docs/AYAT_OPEN_SOURCE_UPGRADE_RESEARCH.md`, `docs/AYAT_MASTER_ARCHITECTURE.md` and the relevant subsystem docs.
3. Read the relevant skills under `.agents/skills/*/SKILL.md`; use only skills relevant to the current task.
4. Fetch the latest remote refs. Inspect `git status`, open PRs, recent commits, changed-file diffs and `docs/agent-ledger.md`.
5. Map the actual runtime, callers, interfaces, tests and current implementation before proposing edits. Treat docs as guidance, verify against code.

## Execution rules
- Reuse and improve existing modules; do not create parallel brains, registries, event buses, memories, voice pipelines or dashboards.
- Do not overwrite another agent's branch or uncommitted work. Use a dedicated branch and coordinate overlapping edits through PRs.
- Work in small, testable phases. Research third-party tools only when needed; verify maintenance, licence, hardware cost and integration fit.
- Preserve the product requirements: AYAT is separate from DAZY; spoken interaction target is Hinglish and Urdu; prioritize free/open-source and lightweight operation.
- Preserve security, permission ceilings, approvals, secrets hygiene and auditability.
- Run real focused tests and applicable builds. Mark unavailable checks NOT RUN. Do not fake/demo a passing integration.
- Append a factual handoff entry to `docs/agent-ledger.md`, commit, push and open/update a PR to `main`. Never merge or deploy without explicit authorization.

## Required deliverables
1. Current-state map and honest IMPLEMENTED / PARTIAL / MISSING / BLOCKED matrix.
2. Proposed smallest safe change set and acceptance criteria.
3. Implementation with regression tests.
4. Verification report with exact commands and outcomes.
5. Updated agent ledger and PR with base/head SHA, changed paths, risks and next action.

Start by understanding and synchronizing the repository. Do not begin with a rewrite.

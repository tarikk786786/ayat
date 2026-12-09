# AYAT cross-agent handoff protocol

This protocol applies to Antigravity, Cursor, Claude Code, Codex, Copilot, the built-in AYAT dev agent and human contributors.

## One shared source of truth

- Repository rules: `/AGENTS.md`.
- Architecture and product requirements: `/docs/AYAT_PROJECT_BIBLE.md`, `/docs/AYAT_REQUIREMENTS_LEDGER.md`, `/docs/AYAT_MASTER_ARCHITECTURE.md` and subsystem docs.
- Agent workflow and current work: this document plus `/docs/agent-ledger.md`.
- Reusable agent skills: `/.agents/skills/`.
- Tool-specific files are short pointers only. Do not fork the rules into multiple inconsistent instruction sets.

## Start-of-task synchronization

Before editing:
1. Fetch the remote and inspect current branch, clean/dirty state and base SHA.
2. Inspect open PRs, recent commits and workflow results. Read the full diff for any PR that overlaps the intended files.
3. Read the current ledger and relevant subsystem docs.
4. Search for existing implementation, tests, callers, config and interfaces before adding a new module.
5. If the working tree contains uncommitted changes, preserve them. Do not stash, reset or discard without explicit permission.
6. If another agent owns overlapping work, coordinate in its PR or use a separate branch and avoid conflicting writes.

## During implementation

- Use a dedicated branch named `agent/<tool-or-agent>/<short-task>` or `fix/<short-task>`.
- Keep each PR focused and reviewable. Prefer vertical slices over sweeping rewrites.
- Preserve existing architecture and public interfaces unless a migration is planned and tested.
- Add regression tests for bug fixes and contract tests for new integrations.
- Record external research sources, licence and maintenance status before adopting a dependency/repository.
- Keep credentials, private data and machine-specific state out of Git.
- Never auto-merge or deploy production from an agent workflow.

## End-of-task handoff

1. Run the most relevant tests and report exact commands/results. Mark unavailable checks `NOT RUN`, not passed.
2. Inspect `git diff --check`, final changed paths and secrets.
3. Append one entry to `docs/agent-ledger.md`.
4. Commit and push the branch; do not force-push.
5. Open/update a PR to `main` with the standard template. Include base/head SHA and test evidence.
6. Leave a concise handoff comment if another agent is expected to continue.

## Ledger entry format

Each entry should include:
- UTC date/time
- Agent/tool identity (if known; otherwise `unspecified`)
- Branch and PR URL/number
- Base SHA and resulting head SHA
- Goal and implementation summary
- Changed paths
- Tests: `PASS`, `FAIL`, or `NOT RUN` with commands
- Known risks, blockers and next action

Entries are append-only. Correct mistakes with a new correction entry; do not rewrite history.

## What agents can and cannot see

An agent can understand committed/pushed changes by reading the remote branch, PR diff, commits and ledger. It cannot see another machine's uncommitted edits, local terminal state, local environment variables or hardware test results. If that state matters, the owning agent must publish a safe summary or push a branch. Never infer invisible work.

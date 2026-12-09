---
name: project-intake-audit
description: >-
  Audits an unfamiliar repository and records its actual code, stack, integrations, tests and risks before changes. Don’t use for code-only questions.
---

# Project Intake and Audit

## Objective
Create a verified map of the repository and current runtime without changing product code.

## Procedure
1. Confirm workspace/repository root and project boundaries.
2. Inspect `git status`, branch, recent commits, remotes and submodules. Preserve dirty/untracked user work.
3. Run `scripts/audit_project.py` from the kit if available. Treat it as a file inventory only, not as a substitute for source review.
4. Identify package manifests, lockfiles, runtime versions, app entry points, services, API routes, database schemas/migrations, providers, agents, skills, MCP, tools, workers, jobs, deployment and CI.
5. Read the source paths behind the most important user-facing features. Trace at least one real end-to-end flow per major area.
6. Run existing test/lint/typecheck/build commands only when safe and note baseline results.
7. Detect mock/static data, TODO-only features, dead routes, duplicate services and unconnected controls.
8. Never inspect secret values. Exclude `.env`, credentials, private keys, tokens and browser profile stores from report contents.
9. Create `docs/adaptation/CURRENT_STATE_AUDIT.md` and `PROJECT_PROFILE.md` using the templates.

## Required report
- Verified stack and versions.
- Project structure and entry points.
- Data stores and migration history.
- API/event contracts and integration points.
- Feature status: working, partial, mocked, broken, absent or unknown.
- Baseline test/build results.
- Risks, unknowns and constraints.

## Stop conditions
Do not modify source files, run migrations, install packages or execute repository scripts during the read-only audit. If a command is unsafe or unavailable, document it and continue with static inspection.

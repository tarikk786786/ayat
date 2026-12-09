# 08 — Adapting an existing project safely

## Before changing anything

1. Check repository root, remote, current branch, status and recent history.
2. Identify uncommitted, untracked and ignored user work. Do not stage or commit secrets.
3. Determine current install/build/test commands.
4. Create a backup/checkpoint only if safe; do not commit without permission if project policy forbids it.
5. Capture the baseline test/build state.

## Compatibility map

For every interface being changed, record:

- Current route/API/event/schema and clients.
- Desired target contract.
- Adapter/compatibility strategy.
- Deprecation plan, if any.
- Data migration, backup and rollback.
- Tests proving old and new paths work.

## Database migrations

- Inspect current schema and migration tool.
- Back up persistent data before migration.
- Prefer additive migrations; avoid destructive column/table drops in the same release that introduces replacements.
- Test upgrades from a copy of the current database and from a clean install.
- Test application rollback and data restore.
- Never run a destructive migration on production without explicit approval.

## API and frontend migration

- Version contracts when breaking changes are unavoidable.
- Preserve old clients with adapters during migration where practical.
- Generate types from the canonical schema if the project supports it.
- Test client/backend compatibility and real-time event reconnection.

## Provider/tool migration

- Keep provider-specific code behind adapters.
- Migrate configuration without printing keys.
- Use feature flags and health checks.
- Test the old provider path and new provider path independently.
- Keep a deterministic fallback and a rollback switch.

## Release and rollback

- Record changed files, DB migration IDs, dependency changes and environment variables (names only).
- Tag or checkpoint the tested release if authorized.
- Provide exact rollback steps for code, schema and configuration.

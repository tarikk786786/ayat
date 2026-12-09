---
name: testing-verification-release
description: >-
  Plans and runs backend, frontend, API, agent, provider, security, migration and release tests. Don’t claim unrun tests passed.
---

# Testing, Verification and Release

## Before implementation
Record baseline test, lint, typecheck and build results. Record known failures separately.

## For each feature slice
- Unit tests for business logic and adapters.
- Contract tests for API, event and tool schemas.
- Integration tests for database/provider/tool interactions.
- End-to-end test for actual user journey.
- Negative/failure tests: invalid input, unavailable provider, timeouts, cancellation, duplicate requests and permission denial.
- Security tests for prompt injection, untrusted tools, secrets and path/command boundaries.
- Performance/resource tests against agreed target hardware.

## For UI
- Test no inert buttons, no mock state masquerading as live data.
- Validate loading, empty, error, offline and permission states.
- Run responsive, keyboard, focus and accessibility checks.

## For voice
- Test STT and TTS independently.
- Test configured speaker and language mapping, interruption, devices and fallback.
- Verify no unintended male/female or profile switching where a fixed assistant voice is required.

## Release
- Clean install and start.
- Upgrade and rollback.
- Backup and restore.
- Dependency/licence/security report.
- Documentation and changelog.

Record command, environment, exit code, test count and evidence. Report unavailable APIs/credentials/hardware honestly. Keep pre-existing failures separate from regressions.

---
name: documentation-handoff
description: >-
  Creates accurate architecture, setup, operations and handoff docs from verified code and test evidence. Don’t invent project behaviour.
---

# Documentation and Handoff

## Documentation must match reality
- Project README and supported runtime versions.
- Architecture diagrams and module responsibilities.
- Setup, configuration and install steps.
- Environment variable names (never secret values).
- API/event/tool contracts.
- Database schema and migration/rollback steps.
- Agent, provider, skill, MCP and plugin registry behaviour.
- Permissions and threat model.
- Operational logs, health checks, backup/restore and troubleshooting.
- Testing commands and known limitations.

## Final delivery report
Include:
1. User-requested outcomes completed.
2. Actual files/modules changed.
3. New dependencies, versions and licences.
4. Migrations and configuration changes.
5. Tests run and exact results.
6. Live integrations verified vs adapter-only tests.
7. Remaining blockers, risks and deferred work.
8. How to start, stop, configure and troubleshoot.
9. Rollback and recovery steps.

Do not say “fully complete,” “all tests pass” or “integration works” without evidence. Be precise about partial work.

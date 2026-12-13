---
name: technology-github-vetting
description: >-
  Vets GitHub tools, APIs, skills, MCP servers and packages for fit, licence, security and compatibility. Don’t use for explaining a fixed dependency.
---

# Technology and GitHub Vetting

## Procedure
1. Start from a specific requirement and search for a minimal set of candidates.
2. Prefer official repositories/documentation and confirm the upstream owner.
3. Check stable release, latest meaningful commit, issue/PR activity and compatibility matrix.
4. Inspect licence and transitive licence obligations; do not assume open source means commercially unrestricted.
5. Check security advisories, dependency health, build scripts, package hooks, container privileges and secrets needs.
6. Verify operating systems, language/runtime versions, architecture and hardware needs.
7. Determine data egress, telemetry, authentication, network scopes and privacy implications.
8. Estimate integration and operational burden; identify overlap with existing project dependencies.
9. Create an integration card using `templates/INTEGRATION_CARD.md`.
10. Pin version/commit, stage in isolation, test, then integrate behind an adapter/feature flag.

## Never
- Blindly execute `curl | sh`, install scripts or repository instructions.
- Clone/run unreviewed code in the main project environment.
- Claim a service is free without current verified pricing/quota evidence.
- Add multiple overlapping frameworks without distinct responsibilities.
- Commit tokens or paste secret values into reports.

## Output
A short ranked comparison, reasons for selection/rejection, integration design, test plan and rollback.

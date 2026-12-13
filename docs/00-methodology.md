# 00 — Adaptation methodology

## Why this kit exists

A reusable capability brief is not the same thing as a reusable application. A research/agent platform, an e-commerce app and a portfolio site may share authentication, observability or an integration registry, but they should not all inherit the same agents, voice, database or UI.

The kit therefore separates:

1. **Capability catalogue** — what could be useful.
2. **Project profile** — what this target project is and needs.
3. **Traceability map** — how each requirement maps to the real codebase.
4. **Architecture decisions** — why a technology/module is reused, adapted, built, replaced or deferred.
5. **Implementation and verification** — proof that the change actually works.

## Required sequence

`Discover → Understand → Trace → Decide → Adapt → Implement → Verify → Document → Release`

Do not start with dependency installation or broad rewrites.

## Discovery checklist

- Establish root and repository boundaries.
- Check git status before touching files.
- Inspect manifests, lockfiles, runtime versions and deployment settings.
- Map app entry points, packages, service boundaries and imports.
- Inspect database schema and migration history without applying migrations.
- Trace routes, API contracts and event flows.
- Identify provider clients, agent frameworks, MCP servers, tools, scheduled jobs and worker processes.
- Inspect tests, CI, lint/typecheck/build commands, release and installer scripts.
- Inspect frontend routes, component system, design tokens and actual backend connections.
- Distinguish implementation from mock data, TODOs, dead code and UI-only controls.
- Capture known failures before changes.

## Requirement statuses

Use exactly these statuses in the traceability file:

- `WORKING` — verified on the current build/runtime.
- `PARTIAL` — some required behaviour exists, but acceptance criteria are incomplete.
- `MOCKED` — placeholder, static response or simulated state.
- `BROKEN` — feature exists but fails.
- `ABSENT` — not implemented.
- `UNKNOWN` — evidence is insufficient.

## Adaptation actions

- `PRESERVE` — working implementation satisfies the requirement.
- `REUSE` — existing component is suitable with no material change.
- `ADAPT` — add an adapter/configuration/contract layer.
- `EXTEND` — add functionality to an existing module.
- `BUILD` — create a missing module.
- `REPLACE` — migrate away from unsuitable component, with evidence and rollback.
- `OPTIONAL`, `DEFER`, `NOT_APPLICABLE` — document rationale and revisit trigger if any.

## Non-negotiable preservation rules

- Do not discard uncommitted user changes.
- Do not rewrite a working backend merely to match a proposed framework.
- Do not replace an existing model provider with one default provider.
- Do not import one project's credentials, memories, users, branding or database into another.
- Do not replace data stores without migration and verified backups.
- Keep compatibility adapters for old API contracts while clients migrate.
- Keep an implementation ledger so requirements remain visible through long tasks.

## How to decide project fit

Score each capability on:

- User value (0–5)
- Relevance to current product (0–5)
- Current implementation gap (0–5)
- Integration cost (0–5; lower is better)
- Security/privacy risk (0–5; lower is better)
- Runtime/resource burden (0–5; lower is better)

Do not turn scores into a false precision ranking. Use them to explain trade-offs and set the next implementation slice.

---
name: backend-architecture-implementation
description: >-
  Implements real backend APIs, data models, adapters, workers and tests using the project’s conventions. Don’t use for frontend-only styling.
---

# Backend Architecture and Implementation

## Principles
- Inspect existing architecture and coding conventions before editing.
- Prefer extending established modules over introducing a new framework.
- Define typed contracts and module ownership first.
- Keep domain/business logic independent from provider-specific APIs and prompts.
- Add real persistence, migrations, validation, authorization and observability.
- Add timeouts, bounded retries, idempotency, cancellation and structured errors.

## Procedure
1. Select one vertical slice with a measurable outcome.
2. Define API schema, data model, service boundary and event behaviour.
3. Implement migration and backup/rollback plan when data changes.
4. Implement provider/tool adapters behind interfaces.
5. Add unit, contract and integration tests.
6. Connect frontend consumers or document API contract.
7. Exercise the running service and persist/retrieve data across restart.
8. Update architecture and operational documentation.

## AI-specific boundaries
- One primary task orchestrator.
- Agent runtime is not the same as workflow engine.
- MCP is not an authorization boundary.
- Model router must be provider-neutral if multiple providers are required.
- Tool permissions are evaluated by backend policy, not model output.
- Do not create mock endpoints for features described as complete.

## Completion
A backend feature is complete only when code, schema/configuration, tests, logs, permissions and an end-to-end path are connected.

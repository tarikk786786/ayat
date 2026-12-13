---
name: architecture-reverse-engineering
description: >-
  Reverse-engineers architecture, data flows, contracts and module boundaries for safe adaptation. Don’t use for visual-only feedback.
---

# Architecture Reverse Engineering

## Objective
Explain how the target project really works and design the smallest safe architecture that meets the current requirements.

## Procedure
1. Trace entrypoints, route registration, dependency injection, service calls, database access and external providers.
2. Diagram important flows from client to backend to storage/provider/tool and back.
3. Identify ownership of task state, model routing, agent runtime, tool execution, event transport, workflows, memory, policy and telemetry.
4. Detect competing orchestrators, duplicate brokers/databases, circular dependencies and direct cross-module imports.
5. Define target components and versioned contracts. Prefer a modular monolith unless independent deployment/scale/fault isolation is justified.
6. Keep one primary task orchestrator. Treat Hermes-like runtimes, MCP, event buses and workflow engines as separate capabilities with explicit boundaries.
7. Create ADRs for non-trivial choices and diagrams in `docs/adaptation/`.
8. Include failure paths, restart recovery, timeouts, cancellation and data ownership.

## Deliverables
- Current-state diagram.
- Target-state diagram.
- Component responsibility matrix.
- API/event/data contracts.
- Dependency and coupling analysis.
- Migration and rollback map.
- ADRs with alternatives and consequences.

Do not propose technologies before understanding the current implementation and constraints.

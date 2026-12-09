# 05 — Reusable implementation roadmap

This roadmap is a menu. Antigravity must reorder, merge or skip phases based on the current project's audit. It must not create a phase just to match a template.

| Phase | Outcome | Exit gate |
|---|---|---|
| 0. Scope and identity | Project goal, user outcome, boundaries, non-goals | User request is converted to measurable requirements |
| 1. Repository audit | Actual source map, current behaviour, risks and baseline | Existing features and failures are documented |
| 2. Preservation baseline | Git/worktree checkpoint, backup/migration strategy | No user work/data is at risk |
| 3. Requirement traceability | Every request mapped to code/action/test | No requirement silently omitted |
| 4. Target architecture | Module boundaries, contracts, data flows and ADRs | Architecture is compatible with project constraints |
| 5. Provider and capability abstractions | Model/tool/plugin interfaces where needed | Provider/tool changes do not leak into domain logic |
| 6. Backend foundation | Real services, schemas, migrations, API and workers | Health checks and contract tests pass |
| 7. Intelligence and agents | Orchestrator, model adapters, specialist workers as needed | Task trace and fallback paths verified |
| 8. Memory/data | Persistence, search, retention and migration | Persist/retrieve/export/delete tests pass |
| 9. Capability integrations | MCP, APIs, skills, GitHub, browser, OS, messaging | Permissions, schemas and end-to-end tests pass |
| 10. Voice/multimodal | STT/TTS, camera/screen or media only if required | Input/output roles, privacy controls and device tests pass |
| 11. Automation | Scheduled/event-driven workflows and recovery | Duplicate/retry/cancel/restart behaviours verified |
| 12. Frontend design and integration | Real UI states and API connections | Accessibility and end-to-end flows pass |
| 13. Security hardening | Threat model, policy, sandbox, secrets and audit | Sensitive actions cannot bypass policy |
| 14. Observability | Structured logs, traces, metrics and diagnostics | Every key operation is traceable |
| 15. Performance | Hardware/runtime profiling, budgets and tuning | Meets agreed target envelope |
| 16. Migration and compatibility | Additive migration, adapters, rollback | Existing clients/data continue to work |
| 17. Full regression | Unit/integration/E2E/accessibility/security | No unexplained regressions |
| 18. Packaging and deployment | Install, config, upgrades and release artifacts | Clean install/start/upgrade/rollback verified |
| 19. Handover and maintenance | Docs, runbooks, ownership and open issues | Another developer can operate and extend it |

## Vertical-slice principle

Prefer delivering one complete user journey end-to-end over scaffolding ten disconnected services. For an agent feature, a slice should include UI/API, orchestration, tool permission, actual execution, persisted trace, error handling and verification.

## Resource-aware implementation

For constrained computers, measure first. Avoid running every model/service at once. Use on-demand workers, queue limits, model unloading, configurable frame rates and task priorities. For cloud systems, measure cost, latency, concurrency and availability before scaling.

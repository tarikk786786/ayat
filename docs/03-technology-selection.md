# 03 — Technology selection and GitHub adaptation

## Do not choose a stack by popularity

Evaluate the project's existing stack and user constraints first. A candidate must solve a demonstrated gap.

## Candidate categories and examples

These are starting points for evaluation; versions, pricing, licensing, compatibility and maintenance must be checked at implementation time.

| Need | Candidate examples | Selection guidance |
|---|---|---|
| Agent orchestration | LangGraph, Pydantic AI, other framework already used | Choose one primary task-state owner; use simple code for simple flows |
| Agent runtime/skills | Hermes Agent, existing agent loop, framework-specific runtime | Reuse runtime capabilities through an adapter; don't create competing task control planes |
| Model routing | LiteLLM, OpenRouter, provider SDKs behind native interface | Multi-provider support, fallback and observability; avoid provider lock-in |
| Local inference | Ollama, llama.cpp | Benchmark against hardware and quantization support |
| Tool protocol | Official MCP SDKs | MCP is a protocol, not a security boundary |
| Browser | Playwright, browser-specific tools | Prefer accessibility/DOM interactions; visual fallback when needed |
| Desktop control | OS-native automation libraries | Check OS support and permission scope |
| Memory | existing SQL DB, SQLite, PostgreSQL, pgvector, Qdrant | Start with current DB; add vector store only after retrieval need is proven |
| Workflow durability | Temporal, existing job system, APScheduler | Durable engine only for long-lived/restart-safe workflows |
| Event transport | NATS JetStream, Redis Streams, existing message broker | Use one event transport; don't duplicate queues |
| Voice STT | faster-whisper, whisper.cpp, sherpa-onnx or existing API | Benchmark latency, language coverage, model size and device support |
| Voice VAD/wake word | Silero VAD, openWakeWord | Opt-in wake word; privacy and false activation checks |
| Voice TTS | existing engine, Piper, VEXYL-TTS or other compatible engines | Check voice quality, languages, licence, model provenance and fallback policy |
| Vision | OpenCV, MediaPipe, OCR/detection libraries | Only enable sensors and models needed by the product |
| Observability | OpenTelemetry, Langfuse, Prometheus, Grafana, Sentry | Begin with structured logs and traces; avoid a huge stack for small apps |
| Secrets/security | platform secret store, Infisical, Vault, OPA | Keep secrets outside source and model context |
| Desktop shell | Tauri, Electron, native shell | Preserve existing shell unless there is a reason to change |
| Frontend | existing framework, React, Vue, Svelte, etc. | Keep user journeys and design system coherent |

## Candidate repository vetting checklist

For every GitHub repository or package, record:

1. Official repository URL and owner.
2. Latest stable release and last meaningful commit date.
3. Maintainer responsiveness and issue/PR health.
4. Licence, transitive licences and commercial redistribution terms.
5. Security advisories, CVEs and dependency health.
6. Supported runtimes, target operating systems and architecture.
7. Installation scripts, post-install hooks and binary downloads.
8. Secrets, network and filesystem permissions required.
9. Telemetry, external data transfer and retention.
10. API/SDK stability, deprecation policy and breaking changes.
11. CPU/RAM/GPU/storage and bandwidth footprint.
12. Integration method, adapter complexity, tests and rollback.
13. Whether it duplicates something already in the codebase.

## GitHub auto-adaptation process

1. Discover candidates by requirement, not by broad “install everything” search.
2. Fetch repository metadata, README, licence, releases, manifests, dependency lockfiles and security notices.
3. Inspect actual source and install scripts before execution.
4. Compare to the project's runtime, architecture, licence and threat model.
5. Create an integration card and test plan.
6. Clone/pin into a disposable workspace or controlled branch.
7. Generate a thin adapter around a stable interface; don't patch upstream internals when avoidable.
8. Add contract tests, permissions and observability.
9. Run dependency and licence checks.
10. Enable behind a feature flag and test with synthetic/non-sensitive data.
11. Promote only after acceptance tests pass.
12. Record provenance, version, configuration, owner, health, update path and rollback.

## Capability manifest example

See `../templates/CAPABILITY_MANIFEST.schema.json`. The registry should know what a capability is allowed to do before it is callable.

## Model provider adapter contract

A provider adapter should declare supported modalities, model IDs, context limits, tool/function calling, structured output, streaming, embeddings (if any), pricing/free-tier metadata source and health state. The router should select by task, quality requirement, latency, quota, cost, privacy and availability. Keep provider-specific response fields out of domain logic.

## Free-tier and price metadata

Never hard-code a claim that a provider is “free forever.” Store source URL and last-checked time for pricing/quota information; mark unknown when unavailable. Route to a paid provider only when the project/user policy permits it.

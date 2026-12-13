# 01 — Reusable capability catalogue

This catalogue captures the broad capabilities discussed in the source brief. It is a menu and traceability baseline, not a requirement to install everything in every project.

For each row, the target-project audit must set `required`, `useful`, `optional`, `deferred`, or `not applicable`, then map to existing/new modules and acceptance tests.

## A. Intelligence and provider layer

- Multi-provider LLM access: Gemini, Groq, NVIDIA NIM, OpenRouter, DeepSeek, Hugging Face inference, and other providers explicitly selected for a target project.
- Local model runtimes where useful: Ollama, llama.cpp and compatible runtimes.
- Provider-neutral request/response contracts.
- Task-based model routing (reasoning, coding, fast chat, vision, embeddings, structured extraction).
- Fallback, health checks, retries, timeouts, context-window checks, rate-limit handling and cost/free-tier tracking.
- Explicit provider/model configuration; no single-provider hardcoding.
- Model evaluation and task-specific quality metrics.

## B. Agent and orchestration layer

- One primary task orchestrator with durable task state.
- Specialist agents and subagents; delegated tasks, parallel execution and handoffs.
- Planning, task decomposition, prioritisation, dependencies, checkpoints and resumability.
- Tool-use loop and structured outputs.
- Agent registry, role/prompt configuration, tool scopes and health checks.
- Result verification, confidence/evidence capture and bounded retries.
- Agent-to-agent messages through defined contracts, not direct uncontrolled access.
- Optional named roles from the reference concept: NOVA (research), ORIN (coordination/reasoning), VESK (execution), LUMA (vision), KIRA (personal interaction), DASH (monitoring), LOOP (automation). Names and roles are configurable and must not be imposed on unrelated products.

## C. Skills, plugins, MCP and universal integrations

- Skill registry for reusable procedures/instructions.
- MCP server discovery, install/configuration, connection state and tool listing.
- API/SDK connectors, webhooks and OAuth integrations.
- GitHub repository/README/release/license/dependency analysis.
- Compatibility adapters and versioned tool contracts.
- Capability manifest with input schema, output schema, permissions, risk, network use, dependencies, OS/runtime compatibility, timeout, health and provenance.
- Plugin marketplace/catalogue UI with search, version, source, trust state and install history.
- Install/update/uninstall, staged configuration, health checks, dependency pinning, rollback and audit.
- Skill generation from a verified workflow, with human review and tests.
- Discovery must not mean automatic execution of untrusted code.

## D. Persistent memory and knowledge

- Working/context memory.
- Episodic history and task outcomes.
- Semantic facts and knowledge retrieval.
- Procedural knowledge/skills.
- Project/repository memory.
- User preferences (only when appropriate and user-approved).
- Structured relational storage, full-text retrieval and optional vector retrieval.
- Document/PDF/code ingestion, chunking, metadata, source citations and deduplication.
- Retention, correction, export and deletion controls.
- Optional Obsidian/Markdown knowledge-base connector.

## E. Research and discovery

- Web search and source verification.
- GitHub search and repository analysis.
- Documentation ingestion and change tracking.
- Academic paper discovery and document extraction.
- Website crawling/scraping with policy and rate-limit awareness.
- News monitoring, fact checks and sourced reports.
- YouTube/media transcription where permitted.
- Research history and stored source provenance.

## F. Browser, computer and development execution

- Browser automation and page understanding.
- Desktop application control when supported.
- Screen capture/understanding under explicit permission.
- Filesystem operations restricted to approved roots.
- Terminal/Python execution with isolated workspaces, quotas and command policies.
- Git, GitHub, issue/PR and code review workflows.
- Docker/Podman/VM/WSL-based sandboxes where appropriate.
- Test/build/deploy integrations; deployment approval and rollback.
- Multi-step workflows with screenshots, logs, task IDs and verification evidence.

## G. Voice and conversation

- Microphone/device selection, voice activity detection and wake-word (opt-in).
- Speech-to-text, text normalization, language detection and turn-taking.
- Streaming and interruptible speech output.
- Text-to-speech with explicit speaker/voice profile mapping.
- Multi-language profiles and predictable language switching.
- Emotion/prosody configuration only when supported by the engine.
- Conversation memory and live activity status.
- Voice fallback must be explicit; never silently switch to an unintended gender/voice.
- Input speaker identity and assistant output voice are separate concepts. Do not infer speaker identity solely from voice pitch.
- For the AYAT-specific example only: evaluate VEXYL-TTS profiles Divya (Hindi/Hinglish) and Zainab (Urdu), while verifying actual compatibility, licence and availability before adoption.

## H. Vision and perception

- Image, screenshot and document understanding.
- OCR, object detection and video processing.
- Camera integration with explicit permission, visible active indicator and retention controls.
- Optional face/person detection only where legally and ethically appropriate; no covert monitoring.
- Resource-aware frame sampling, local processing and configurable quality.

## I. Automation and communication

- Scheduled and recurring tasks.
- Event-triggered workflows, queues, retries and dead-letter handling.
- File/project/web change monitoring.
- Calendar, email, messaging and notification connectors.
- Cross-device sync/remote access where required and secured.
- Workflow designer and approval gates.

## J. Desktop/product interface

- Product-specific dashboard/home, global search and notifications.
- Agent/task/workflow timeline where relevant.
- Capability/plugin manager and settings.
- Live logs, status, metrics and permission prompts from real backend data.
- Browser/terminal or workspace windows only where product utility supports them.
- Responsive desktop/tablet/mobile design as required.
- Accessibility, keyboard navigation, focus, contrast and reduced-motion behaviour.
- Design system, tokens, component library, empty/error/loading states and interaction specs.
- Clean, premium, human-crafted design baseline; avoid neon/AI-template styling unless requested by the brand.

## K. Observability, operations and recovery

- Structured logs, metrics, traces and audit events.
- Provider/agent/tool/task timings and outcomes.
- Resource usage, quotas, cost and rate limits.
- Service health and dependency status.
- Error tracking, alerting and diagnostic bundles.
- Backups, restore tests, database migration tracking and recovery procedures.
- Feature flags, staged rollout, changelog and rollback.

## L. Security and governance

- Authentication, RBAC/ABAC and scoped service identities.
- Secret management and encryption.
- Tool/agent-level permissions and approval policies.
- Sandboxing and process/resource quotas.
- Prompt-injection and untrusted-content handling.
- Dependency, image, licence and provenance checks.
- Audit trails, retention and data deletion.
- Emergency stop/cancellation.
- Safe defaults for external network, camera, microphone, filesystem, terminal, messages and publishing.

## M. Product-specific capabilities outside AI

The project audit must also preserve and map its own domain requirements: commerce/catalogue, payments, inventory, SEO, analytics, CRM, content publishing, user onboarding, subscriptions, reporting, admin, localization, offline use, or any other features already present. The AI catalogue must never crowd out the actual product's primary purpose.

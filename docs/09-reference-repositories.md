# 09 — Reference repositories and where they fit

**Use these as discovery starting points, not an instruction to install all of them.** Upstream branches, releases, licences, terms, pricing and compatibility change. Re-check official sources at the time of integration and record the verified version/date in an integration card.

## Agent orchestration, runtimes and AI gateways

| Project | Official source | What it provides | How to adapt it |
|---|---|---|---|
| Hermes Agent | https://github.com/NousResearch/hermes-agent · https://hermes-agent.nousresearch.com/docs/ | Agent runtime, skills, tool use, memory, provider flexibility and execution backends | Evaluate as a reusable agent runtime/skill foundation or separate worker. Keep the target product's primary task orchestrator and policy layer independent. |
| LangGraph | https://github.com/langchain-ai/langgraph | Stateful graph orchestration, checkpoints and controlled agent workflows | Use as primary orchestrator only if the current project needs explicit state graphs, delegation and resumability. |
| Pydantic AI | https://github.com/pydantic/pydantic-ai | Typed agent interfaces, tool contracts and structured outputs | Use for typed agent/service boundaries or focused agents; it need not replace the primary orchestrator. |
| LiteLLM | https://github.com/BerriAI/litellm | Unified model/provider interface and gateway features | Put behind a model-router interface. Verify exact provider/model support, cost semantics and security configuration. |
| OpenClaw | https://github.com/openclaw/openclaw | Personal-agent gateway and communication/channel-oriented automation | Study for messaging, sessions and event-driven interaction. Avoid running a duplicate master control plane. |
| OpenHands | https://github.com/All-Hands-AI/OpenHands | Software engineering agent workflows and execution environments | Evaluate for coding tasks in an isolated worker; preserve the project's own repository permissions. |
| Dify | https://github.com/langgenius/dify | AI application/workflow platform | Consider for visual workflow authoring or internal AI apps; avoid duplicating an existing workflow layer. |

## Models, local inference and memory

| Project | Official source | What it provides | How to adapt it |
|---|---|---|---|
| Ollama | https://github.com/ollama/ollama · https://ollama.com/ | Local model serving and model lifecycle | Use as one replaceable local inference provider; benchmark memory, speed and model quality. |
| llama.cpp | https://github.com/ggml-org/llama.cpp | Quantized local inference and lower-level control | Consider for constrained hardware or direct GGUF control; compare actual target-device performance. |
| pgvector | https://github.com/pgvector/pgvector | Vector similarity in PostgreSQL | Use if PostgreSQL is already the canonical database and semantic retrieval is needed. |
| Qdrant | https://github.com/qdrant/qdrant | Dedicated vector database | Add only when vector workload justifies a separate service. |
| sqlite-vec | https://github.com/asg017/sqlite-vec | Vector search extension for SQLite | Consider for lightweight local apps; verify maturity, platform builds and recovery before making it critical. |
| Docling | https://github.com/docling-project/docling | Document parsing and extraction | Add to document-ingestion workers; isolate parsers and limit file size/type. |
| Obsidian | https://obsidian.md/ | Human-readable local knowledge workspace | Integrate via Markdown/vault conventions or approved plugins. It should not replace the application's canonical database by default. |

## Skills and tool protocol

| Project | Official source | What it provides | How to adapt it |
|---|---|---|---|
| MCP Python SDK | https://github.com/modelcontextprotocol/python-sdk · https://py.sdk.modelcontextprotocol.io/ | Official Python SDK for MCP clients and servers | Build MCP adapters/servers; apply the target application's own authorization, schema validation and audit around every call. |
| Agent Skills specification | https://github.com/microsoft/skills/blob/main/.github/docs/skills.md | Portable `SKILL.md` folder format | Store focused, versioned skill folders in workspace skill directories; validate metadata and keep instructions narrow. |

## Browser, desktop and development execution

| Project | Official source | What it provides | How to adapt it |
|---|---|---|---|
| Playwright | https://github.com/microsoft/playwright · https://playwright.dev/ | Browser automation and testing | Prefer semantic/accessibility-based interactions and deterministic test fixtures. |
| Playwright MCP | https://github.com/microsoft/playwright-mcp | Browser tools exposed via MCP | Enable only needed tools; scope browser profiles and data. |
| Stagehand | https://github.com/browserbase/stagehand | Higher-level AI-assisted browser automation | Evaluate for dynamic sites; keep deterministic locators/tests and verify every action. |
| pywinauto | https://github.com/pywinauto/pywinauto | Windows desktop application automation | Use only for supported Windows apps under explicit desktop-control permissions. |
| GitPython | https://github.com/gitpython-developers/GitPython | Python interface to Git repositories | Use for scoped repo operations; never expose force-push or destructive Git operations without approval. |

## Voice, streaming and perception

| Project | Official source | What it provides | How to adapt it |
|---|---|---|---|
| faster-whisper | https://github.com/SYSTRAN/faster-whisper | Speech-to-text implementation using CTranslate2 | Benchmark language/latency and model size; keep transcription separate from assistant identity. |
| Silero VAD | https://github.com/snakers4/silero-vad | Voice activity detection | Use to segment speech and support turn-taking; tune for the actual microphone/noise environment. |
| openWakeWord | https://github.com/dscripka/openWakeWord | Local wake-word detection | Optional and opt-in; expose microphone state and false-trigger controls. |
| Piper | https://github.com/OHF-Voice/piper1-gpl | Local neural text-to-speech | Review current model and software licences; validate voice quality and output-device routing. |
| LiveKit Agents | https://github.com/livekit/agents | Realtime voice/video agent infrastructure | Consider for streaming multi-device sessions; unnecessary for simple local push-to-talk. |
| OpenCV | https://github.com/opencv/opencv | Image/video processing | Use for image capture and classic vision operations; restrict camera scope and frame rate. |
| MediaPipe | https://github.com/google-ai-edge/mediapipe | Perception pipelines and landmarks | Add only for required vision tasks; benchmark device support and privacy. |
| Ultralytics YOLO | https://github.com/ultralytics/ultralytics | Object detection and vision models | Check AGPL/commercial licensing implications before product distribution. |

## Workflows, events and observability

| Project | Official source | What it provides | How to adapt it |
|---|---|---|---|
| Temporal | https://github.com/temporalio/temporal · https://docs.temporal.io/ | Durable workflow execution and recovery | Add for long-running workflows that must resume across restarts; avoid for simple local schedules. |
| NATS | https://github.com/nats-io/nats-server · https://docs.nats.io/ | Messaging and JetStream persistence | Add when independent services need reliable events; use one event bus, not several overlapping brokers. |
| APScheduler | https://github.com/agronholm/apscheduler | Scheduled jobs | Suitable for simple in-process schedules; persist job state and test restart semantics. |
| Langfuse | https://github.com/langfuse/langfuse | LLM/agent tracing, evaluations and prompt management | Add if AI calls need deeper traces/evals; review self-hosting footprint and data policy. |
| OpenTelemetry Python | https://github.com/open-telemetry/opentelemetry-python | Traces, metrics and instrumentation | Instrument core requests, tasks, tools and providers with shared trace IDs. |
| Prometheus | https://github.com/prometheus/prometheus | Metrics collection and alert rules | Add when service metrics and alerting justify it. |
| Grafana | https://github.com/grafana/grafana | Observability dashboards | Visualize real metrics/logs/traces; do not create fake dashboard values. |
| Loki | https://github.com/grafana/loki | Log aggregation | Add for multi-service log search; small local apps can begin with structured rotating logs. |

## Security, policy and supply chain

| Project | Official source | What it provides | How to adapt it |
|---|---|---|---|
| OPA | https://github.com/open-policy-agent/opa | Policy evaluation engine | Use for centralized authorization when policies outgrow simple application checks. |
| Infisical | https://github.com/Infisical/infisical | Secrets/configuration management | Consider for teams/deployments; never put secret values into logs or model prompts. |
| gVisor | https://github.com/google/gvisor | Container isolation technology | Evaluate only on supported host/runtime combinations; it is not a universal native Windows sandbox. |
| Trivy | https://github.com/aquasecurity/trivy | Vulnerability, dependency and image scanning | Include in CI or integration review where compatible. |
| Authentik | https://github.com/goauthentik/authentik | Identity provider | Consider for multi-user/SSO products; often unnecessary for a single-user desktop app. |
| Tailscale | https://github.com/tailscale/tailscale | Private network connectivity | Consider for controlled remote access; do not expose admin ports publicly by default. |

## Frontend and desktop foundation

| Project | Official source | What it provides | How to adapt it |
|---|---|---|---|
| Tauri | https://github.com/tauri-apps/tauri · https://tauri.app/ | Desktop application shell | Use when a lightweight native desktop shell is appropriate; don't replace an existing working shell without cause. |
| React | https://github.com/facebook/react · https://react.dev/ | Component-based UI library | Use if already selected by the project or a justified new client. |
| Tailwind CSS | https://github.com/tailwindlabs/tailwindcss · https://tailwindcss.com/ | Utility-first styling | Apply consistently through tokens/components; avoid mixing multiple styling systems unnecessarily. |

## Important notes

- A GitHub link is not a compatibility guarantee. Check the project's official current release, docs, licence and security notices before integration.
- Search for alternatives when a project is inactive, incompatible, overpowered or licensed in a way that conflicts with the target product.
- The same tool may be suitable for one project and inappropriate for another.

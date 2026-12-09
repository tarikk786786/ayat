# AYAT — Dependency Register & Integration Decisions

## Keep (already in tree / requirements)

| Dependency | Role | Decision |
|---|---|---|
| PyQt6 | Desktop UI | Keep |
| FastAPI / Uvicorn | Dashboard API | Keep |
| React / Vite / Three / R3F | Web OS | Keep |
| google-genai | Gemini | Keep |
| httpx | Provider HTTP | Keep |
| faster-whisper | Local STT | Add when voice PR lands; optional heavy |
| Playwright | Browser + E2E | Keep as primary browser approach candidate |
| psutil | System metrics | Keep |
| SQLite (stdlib) | Persistence | Keep primary DB |
| Three.js / R3F / Drei | Web 3D OS | Keep — Visual Experience Engine foundation |
| Lucide | Web icons | Keep |
| Zustand | Web visual/UI state | **Adopted V1** (`dashboard/web`) |

See also `docs/AYAT_FRONTEND_EFFECTS_REGISTER.md` for the full animation/effects catalogue decisions.

## Evaluate later (not installing in Phase C)

| Candidate | Purpose | Gate to adopt |
|---|---|---|
| LiteLLM | Model gateway | Multi-provider ops pain exceeds custom chain |
| LangGraph | Orchestration graphs | ORIN façade insufficient |
| Official MCP Python SDK | Real MCP | Phase D start |
| Mem0 / Letta / Graphiti / Cognee / Qdrant | Memory | Measured retrieval failure; pick ONE |
| Temporal / Trigger.dev | Durable workflows | TaskEngine durability gap proven |
| Langfuse / OTel / Phoenix / Opik | Tracing | Cross-process correlation need |
| Silero VAD / Piper / Kokoro / F5 / Chatterbox | Voice | Only replace broken adapters |
| Browser Use / Stagehand / Skyvern / OpenHands | Browser | Only if Playwright insufficient |
| Presidio / Gitleaks / Trivy / Semgrep | Security scanning | CI phase |
| ToolHive / MCP Inspector | MCP ops | After client exists |

## Reject for now

- Auto-pulling large HF voice models on startup  
- Always-on GPU stacks (Audio2Face) on CPU baseline  
- Multiple vector DBs  
- Wholesale InfiniBot/Hermes code merges (license + architecture drift; blueprints only)

## Licensing note

InfiniBot is FSL-1.1-ALv2 (not OSI). Do not copy its code/assets. Hermes used as reference blueprint only.

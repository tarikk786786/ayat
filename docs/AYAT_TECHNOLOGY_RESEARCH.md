# AYAT — Technology Research (2026-12-14, audit-scoped)

Scope note: this records research *required by the unification audit* with
evidence from the three repos on disk. Frameworks not present in any repo
(Hermes, LangGraph, Letta, OpenClaw, OmniRoute, PydanticAI, Mem0, Hindsight
runtime, Graphiti, Pipecat,Kokoro) were **not** adopted by this audit; see
Tool Selection for why each is deferred. No new dependency is introduced by
the audit branch.

## A. Brain / orchestration

| Candidate | Present in repos? | Finding |
|---|---|---|
| Hermes Agent | No (old `docs/AYAT_HERMES_ADAPTATION_BLUEPRINT.md` is a plan only) | Defer: Mark already has orchestrator+TaskEngine; adopting Hermes = second brain. Revisit only if it replaces, not parallels. |
| LangGraph | No | Defer: stateful-graph value is real (checkpoint/approval/recovery) but Mark's `core/autonomous_runtime.py` + TaskEngine already checkpoint tasks (Prompt 4). Adopting LangGraph now duplicates scheduler. Gate: prove a workflow Mark cannot express. |
| Letta | New repo has `memory/hindsight_adapter.py` stub (2 tests) | Defer: Mark memory (ADR-006) is lighter; Letta service = extra process/RAM. |
| OpenClaw / OmniRoute | No | Reject for now: routing already in `brain_orchestrator.py` (17 specs); OmniRoute adds ops surface without measured win. |
| LiteLLM | No (hand-rolled ladders in `core/gemini.py`) | Defer: ladders work + tested; LiteLLM proxy is a second service. Revisit if provider count outgrows ladder maintenance. |
| PydanticAI | No | Defer: Mark uses dict TOOL contracts; typed schemas can be added incrementally without framework swap. |
| MCP (+FastMCP 4) | **Yes, Mark** (`core/mcp/`) | Keep: single gateway, tested (`test_fastmcp_gateway.py`). |
| Hand-rolled orchestrator | **Yes, Mark** | Keep + collapse (ADR-003). |

## B. Frontend / visual

| Candidate | Present? | Finding |
|---|---|---|
| PyQt6 HUD | **Yes, Mark (primary desktop)** | Keep (ADR-004). QPainter avatar costs no GPU — right for Iris Xe/TV target. |
| React 18 + R3F + Three (Mark `/os/`) | **Yes** | Keep as web surface. |
| React 19 + vanilla Three (new Studio) | Yes, new repo | Re-implement concepts only (ADR-001/002); ~6.5 MB bundle too heavy as-is. |
| React Three Fiber/Drei in new repo | No — vanilla Three + 2D canvas fallback | Fallback pattern worth copying (behavior, clean-room): SwiftShader detect → Canvas2D orb. |
| Motion / GSAP / PixiJS / Lottie / Rive | Motion in new repo only | Defer: Mark HUD animates via Qt; add Motion only inside `/os/` if web shell grows. Rive = licensing/cost risk, reject. |
| Web Audio API | New repo (RMS meter, VoiceVisualizer) | Concept adopted for web voice lab; desktop uses sounddevice. |
| Command-center Tauri | Stub only | Drop (ADR-004). |

## C. Voice

| Candidate | Present? | Finding |
|---|---|---|
| Silero VAD ONNX | Old AYAT (unique) | **Adopt via port** (ADR-005). MIT model, ~2 MB, CPU. |
| Silero via torch.hub | Mark `core/human_voice/vad_silero.py` | Replace with ONNX (no torch dependency on old-PC target). |
| openWakeWord | Mark (lazy) | Keep; pin in requirements; "Hey Ayat" custom model still missing. |
| faster-whisper | **Yes, Mark** | Keep (CTranslate2 CPU). whisper.cpp: defer — faster-whisper already integrated/tested. |
| Whisper (OpenAI/Groq API) | Mark providers | Keep as optional cloud STT. |
| Piper TTS | Referenced, not bundled | Optional download-on-demand; license chain per-voice must be checked (new repo flagged this). |
| Kokoro TTS | No | Defer: English-centric; Hinglish/Urdu coverage unproven → violates ADR-007. |
| Edge TTS (hi/ur neural) | Mark `providers/tts_edge.py` | Keep (free, female hi-IN/ur-IN voices exist). |
| Sarvam/VEXYL, Azure | Mark chain | Keep optional w/ user keys; never required. |
| Pipecat | No | Reject for now: full framework duplicates PipelineEngine; revisit only if streaming pipeline outgrows it. |
| EchoGuard | **Yes, Mark+Old** | Keep dual-gate (VAD + content similarity). |

## D. Automation / vision

Playwright (installed browsers on this machine) — keep for browser control:
`actions/browser_control.py`. PyAutoGUI/pywin32 — keep behind permission
broker. Browser-use frameworks: defer (Playwright direct is lighter and
already tested). Screenshot/vision via `core/screenview.py`/`screenact.py`
+ provider vision — keep. MCP computer-use tools: route through FastMCP
gateway only.

## E. Memory / knowledge

Keep Mark: JSON personal memory + SQLite TF-IDF facade (ADR-006).
Candidates deferred: Mem0 (extra service/extraction LLM calls), Hindsight
(new repo adapter stub only), FAISS (real embeddings needed first — none
exist), Graphiti (Neo4j-class ops cost unjustified on 16 GB target),
Letta (above). Revisit embeddings only with a measured retrieval win on
this hardware and a ≤~500 MB model budget.

## F. Verification / self-improvement

Keep Mark: `core/self_engineering.py` AST scanner + 3-mode gate
(suggest_only default), sandbox patching, `verify_push_ready.py` gate,
TestSprite (key-gated). Spec Kit / OpenHands / SWE-agent / Aider: not
adopted — build-time tools only, never runtime brains; Mark's scanner
covers the invested surface. GitHub Actions: Mark has
`.github/workflows/windows-exe.yml`; new repo's `ayat-verification.yml`
(tsc + unittest discover) is a compatible pattern to mirror later.

## Resource envelope (target hardware: i7-12700H, 16 GB, Iris Xe)

- Idle goal: single Python process + optional dashboard; no always-on
  second service (no vector DB, no LiteLLM proxy, no LangGraph server).
- Models on demand: Silero ~2 MB, wake-word ~10 MB, faster-whisper
  configurable (tiny→large), face/hand ONNX already in `models/`.
- Rendering: Qt QPainter / Canvas2D first; WebGL only with software-GL
  fallback. 55″ TV: large type, low-motion mode required (Phase 7).

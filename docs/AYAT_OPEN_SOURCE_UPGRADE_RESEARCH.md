# AYAT open-source upgrade research and requirements map

**Research date:** 2026-12-09  
**Repository:** https://github.com/tarikk786786/ayat  
**Work branch:** fix/ayat-mainline-stabilization-20261209  
**Decision principle:** inspect, benchmark, adapt the smallest useful part; never import a second application or replace working AYAT subsystems without evidence.

## 1. Executive decisions

AYAT already has React + Three.js/R3F, a procedural 3D avatar, a VXE Zustand store, CSS motion tokens, voice adapters, a human-voice façade, ORIN/TaskEngine foundations, SQLite event storage and a shared coding-agent contract. The highest-value work is to connect and verify those systems, not to accumulate libraries.

| Priority | Upgrade | Decision |
|---|---|---|
| P0 | Reconcile product requirements and feature truth | Do now; keep Hinglish + Urdu as the only supported spoken modes |
| P0 | State-driven avatar / VXE feedback | Extend existing R3F + CSS; no new runtime dependency |
| P0 | Voice interruption and streaming tests | Improve existing transports and adapters; do not add a second microphone owner |
| P0 | Real task/tool/MCP execution status | Keep ORIN, TaskEngine, permission gates and event bus as the control plane |
| P1 | Audio-timed viseme lip-sync | Prototype against current avatar before adopting a rig or package |
| P1 | Better voice evaluation | Add consented Hinglish/Urdu test fixtures and latency/quality gates |
| P1 | Durable event / memory / recovery | Borrow event journal, eval and approval patterns; keep SQLite source of truth |
| P2 | Agent graph and richer observability | Add only when real execution events are available |
| P2 | WebGPU VFX and postprocessing | Defer until measured device support and FPS justify it |

## 2. Research method and acceptance filter

Research workstreams covered: local and streaming voice pipelines; interruption and WebRTC media transport; avatar lip-sync and facial animation; GPU effects; agent harnesses, memory, event durability and evaluation; Indian-language ASR/TTS.

A candidate is adoptable only if it passes all of these:
1. Direct GitHub source and a readable licence.
2. Relevant, maintained code—not only a demo or a marketing claim.
3. Compatibility with AYAT's Python 3.12 / React 18 / Three.js 0.169 / R3F 8 baseline.
4. Measurable value against current code.
5. No duplicate microphone, model gateway, memory store, event bus, renderer or agent runtime.
6. CPU/RAM/startup cost is acceptable for the existing Windows CPU-first baseline.
7. Supported Hinglish and Urdu quality is demonstrated on representative, consented samples.
8. Fail-safe behavior, observability, tests and rollback path exist.

Search discovery is not a code audit. Licence and capability notes below are candidate-screening evidence; re-check the repository's current LICENSE, release and model-card before installation or distribution.

## 3. Voice and real-time conversation candidates

| Repository | What it contributes | Licence / constraints surfaced | AYAT decision |
|---|---|---|---|
| [huggingface/speech-to-speech](https://github.com/huggingface/speech-to-speech) | Swappable local VAD → STT → LLM → TTS stages, OpenAI Realtime-compatible WebSocket/WebRTC, interruption, optional viseme events | Apache-2.0; default local LLM hardware guidance is high (roughly 16 GB unified memory on Apple Silicon or 24 GB VRAM on NVIDIA; CPU path is slow) | **Architecture reference + optional adapter.** Do not make its default LLM stack mandatory for AYAT's CPU-first PC. |
| [streamcoreai/streamcore-server](https://github.com/streamcoreai/streamcore-server) | WebRTC media plane, adaptive turn-taking, barge-in cancellation, streamed STT/LLM/TTS and session events; can bring an existing agent via HTTP | Apache-2.0 surfaced; Go 1.25+ or Docker; provider setup or local stack | **Future transport evaluation.** Keep AYAT's existing desktop Live and web capture until one transport has a tested migration plan. |
| [Rktim/Boddi](https://github.com/Rktim/Boddi) | Local companion loop, VAD, tool routing, immediate acknowledgements, expressive listening/thinking/speaking states | Licence must be re-checked before reuse | **Study behavior and state mapping.** Do not copy the application runtime. |
| [katipally/openlive](https://github.com/katipally/openlive) | On-device speech and vision, multiple STT/TTS backends, interruption, agent/tool/connector interoperability | Model weights and optional voice cloning have separate licence/consent conditions; hardware and native service requirements vary | **Study modular provider and capability UX.** Not a drop-in AYAT backend. |
| [DeveloperSarim/roman-urdu-speech-to-text](https://github.com/DeveloperSarim/roman-urdu-speech-to-text) | Roman Urdu + English transcription strategy using Faster-Whisper prompts | MIT surfaced; about 600 MB model download / ~1 GB RAM guidance; README platform validation is macOS-centric | **Prototype for Roman Urdu.** Validate Windows, spelling consistency and mixed Hinglish before adoption. |
| [udgamlabs/shruti](https://github.com/udgamlabs/shruti) | Small offline ASR family; surfaced Urdu checkpoint is ~29.7 MB | Apache-2.0 surfaced; benchmark and platform details vary by checkpoint | **High-priority low-resource ASR experiment.** Measure Urdu + code-switch quality on AYAT's test set before routing production traffic. |
| [AI4Bharat/IndicConformerASR](https://github.com/AI4Bharat/IndicConformerASR) | Indian-language ASR including Urdu | MIT surfaced; NeMo stack and large model can be costly | **Benchmark-only alternative.** Do not install the full training stack into the default app. |
| [Loudness-ai/urdu-sukhan-asr](https://github.com/Loudness-ai/urdu-sukhan-asr) | Urdu-English code-switch ASR | Model access is described as non-commercial / request-gated | **Do not ship in AYAT.** Licence/use restrictions conflict with unrestricted distribution. |
| [harrrshall/hinglish-tts](https://github.com/harrrshall/hinglish-tts) | Roman and mixed-script Hinglish TTS experiment | Repository describes commercial-use restrictions for some evaluation/inference assets; quality claims are based on a small evaluation set | **Research only until licence and naturalness are cleared.** Do not package or promise as production TTS. |

### Voice architecture recommendation

- Preserve one audio owner per active session.
- Separate media transport from AYAT's brain: audio in → VAD/turn detection → partial/final transcript → ORIN/conversation → streamed response → TTS/playback.
- Add an explicit cancellation token per turn. A confirmed user barge-in must cancel pending model generation, TTS synthesis and queued playback, not just hide the UI.
- Keep input capture alive during assistant playback only where echo cancellation / playback reference makes it safe.
- Emit correlated events for mic permission, capture start/stop, VAD speech start/end, partial/final transcript, model first-token, TTS first-audio, playback start/end, barge-in and failure.
- Make language routing sticky within a turn and explicitly limited to Hinglish/Urdu product modes. Do not advertise Hindi-only, Odia-only or English-only modes.
- Treat Roman Urdu and code-mixed Hinglish as distinct evaluation cases; Urdu-script support alone is not enough.
- Use model-size/resource profiles and lazy downloads; no automatic multi-GB model pull at app startup.

## 4. Avatar, animation and visual-effects candidates

| Repository | What it contributes | AYAT decision |
|---|---|---|
| [khaledalam/avatoon](https://github.com/khaledalam/avatoon) | R3F avatar component, viseme-driven lip-sync, head motion, blink, morph target control and goal gestures; MIT surfaced | **Study / adapter prototype.** Requires a rigged GLB with morph targets; current AYAT avatar is procedural geometry. |
| [interviewflowai/talking-avatar](https://github.com/interviewflowai/talking-avatar) | Browser-only viseme inference, live audio attachment, brows/blinks, small runtime/model; MIT surfaced | **Study timing/model approach.** README describes English-trained, face-only behavior; not proven for Hinglish/Urdu or AYAT's hand/body gestures. |
| [pmndrs/react-three-fiber](https://github.com/pmndrs/react-three-fiber) | Current React renderer and frame scheduling | **KEEP.** Extend existing renderer. |
| [mustache-dev/Three-VFX](https://github.com/mustache-dev/Three-VFX) | GPU-compute particle effects and WebGPU renderer path | **DEFER.** AYAT uses WebGL; introducing WebGPU runtime now adds compatibility risk. |
| [reifier-k/nachi](https://github.com/reifier-k/nachi) | TSL/WebGPU VFX system | **Do not use in production now.** Its README explicitly marks the project experimental / not production-ready and pins newer Three/R3F requirements. |
| [motiondivision/motion](https://github.com/motiondivision/motion) | DOM animation and layout transitions | **Optional future.** CSS currently covers lightweight status effects; add only if measured UI transition needs justify another dependency. |

### Animation requirements for AYAT

| Real state/event | Companion animation | UI response | Truth rule |
|---|---|---|---|
| Idle | Subtle breathing, natural blink, minimal gaze | Calm ring / low glow | No perpetual expensive particle simulation |
| Listening | Attentive head pose, green aura pulse | Input meter from actual mic RMS | No random fake waveform |
| Thinking | Slight gaze shift, slower gold orbit | Real model/plan status | Do not show “thinking” indefinitely on network stall |
| Speaking | Audio-synced visemes; gentle head motion | Output meter from actual playback amplitude | Do not use a sine wave as word-level lip-sync |
| Executing | Small interruptible gesture | Highlight actual active task/tool node and elapsed time | Only show tools that actually started |
| Completed | Brief expression / success flash | Verified result and completion time | Only after backend verification |
| Interrupted | Stop mouth and playback immediately | Listening/idle transition | Cancellation event must be acknowledged |
| Error | Restrained concerned expression | Readable error + recovery action | Never hide failure behind a success animation |

### Current branch implementation

The upgrade branch adds a CSS/R3F VXE stage layer:
- State-coloured aura rings and orbit motion for listening, thinking, speaking, executing, completion and error.
- A listening meter whose scale is driven by the existing audio-level value.
- A matching state-aware 2D fallback.
- Reduced-motion overrides and no new animation package.

This is a first visual layer, not a complete rig or true viseme lip-sync. The current procedural jaw movement remains an approximation until timed phoneme/viseme data is available.

### Animation engineering rules

- One owner per animated object / morph target. Do not let blink, expression, gaze and viseme controllers overwrite the same channels.
- Prefer audio timestamps as the lip-sync clock; do not use wall-clock timers that drift when frames drop.
- Every animation must be interruptible and return to idle safely.
- Lazy-load any model, postprocessing or optional shader package.
- Keep ECO path at low particle count or 2D CSS; no bloom, GPU compute or always-on high-frequency loops.
- Use actual backend events for task graph and progress animations.
- Respect prefers-reduced-motion and provide a user override.
- Test on low-end integrated graphics, mobile/coarse pointer and WebGL fallback.

## 5. Agent harness, memory, durability and observability candidates

| Repository | What it contributes | AYAT decision |
|---|---|---|
| [ShenSeanChen/waku-agent](https://github.com/ShenSeanChen/waku-agent) | Readable agent loop, SQLite memory, durable event inbox/timers/approvals/outbox, deterministic + model evals, run traces | **Strong architecture reference.** Adapt event durability and evaluation patterns into existing AYAT SQLite/EventBus/ORIN; do not add a second memory store. MIT core surfaced; hosted subdirectory has separate Elastic licence and brand terms. |
| [PersonalJarvis/PersonalJarvis](https://github.com/PersonalJarvis/PersonalJarvis) | Typed event-bus contracts with trace IDs and timestamps; agent orchestration patterns | **Study typed event contracts**; inspect actual repository code and licence before reuse. |
| [AndySakov/metis](https://github.com/AndySakov/metis) | Event log, artifact store, MCP tools, approvals and governance | **Study policy/approval patterns**; verify maturity and maintenance before adoption. |
| [lalalic/agents-relay](https://github.com/lalalic/agents-relay) | Git-backed agent jobs, SQLite source of truth, plans/reviews/recovery | **Study durable multi-agent handoff**; new Rust runtime is not needed to improve AYAT's shared GitHub contract. |
| [VitalyOborin/yodoca](https://github.com/VitalyOborin/yodoca) | Event-driven local agent, extension manifests, supervisor and SQLite event journal | **Study extension boundaries and supervised restart**, not a wholesale kernel replacement. |

### AYAT control-plane requirements

- ORIN remains the sole authority for task planning, risk classification, approvals, delegation and verification.
- Every execution has stable execution_id, correlation_id, parent/task references, selected provider/model, tool calls, permission decisions, status, timestamps, result and verification.
- Persist event before dispatch; use events as notifications, not as the only source of truth.
- Idempotency keys prevent duplicate tool/automation execution after retry or crash.
- Human approval is server-side and bound to a specific action payload, actor, expiry and risk decision.
- Agents have explicit tool allow-lists, timeouts, concurrency and resource ceilings; they cannot self-escalate.
- Skills/MCP status is CONNECTED/READY only after real handshake, health check and smoke invocation.
- Evaluation includes deterministic tests and optional model-judged quality; release gates must not rely only on model self-assessment.
- Keep SQLite/JSON/Markdown as source of truth until a measured retrieval or concurrency limit requires one carefully selected additional service.

## 6. Corrected product-language and voice requirements

AYAT's supported spoken-language scope is:
1. **Hinglish** — conversational code-mixing, including Roman and mixed-script samples.
2. **Urdu** — Urdu script and Roman Urdu.

Not supported as separate product voice modes: Hindi-only, Odia-only and English-only. A model may have wider multilingual capability, but AYAT must not advertise it as a supported mode without an explicit product-owner change.

Required voice acceptance set:
- Hinglish: greetings, everyday conversation, English technical nouns, Indian names, numerals, code-switching and noisy-room samples.
- Urdu: Urdu script and Roman Urdu, everyday conversation, names, numerals and common code-switching with English.
- Pronunciation: Tarik/Tariq dictionary and common local names.
- Conversation: follow-up context, correction, clarification and memory recall.
- Speech: intelligibility, naturalness, pace/prosody and no clipped final words.
- Interruptions: user barge-in during TTS, cancellation propagation and no stale queued audio.
- Latency: VAD-to-final transcript, first model token, first TTS chunk and total turn time.
- Privacy: explicit mic permission, visible listening indicator, stop control and clear retention settings.

No benchmark score is claimed until consented audio fixtures and repeatable evaluation scripts exist.

## 7. Phased delivery plan

| Phase | Work | Exit criteria |
|---|---|---|
| 0 — Truth and baseline | Reconcile docs, current code, PRs, tests and requirements | Feature matrix marks IMPLEMENTED / PARTIAL / MOCKED / NOT RUN with evidence |
| 1 — Visual companion | State aura/orbit/meter, reduced-motion and 2D fallback | Frontend build passes; visual regression checked at ECO/BALANCED |
| 2 — Voice correctness | Hinglish/Urdu fixtures, VAD, streaming transcript, barge-in cancellation | Repeatable tests prove interruption and no stale playback |
| 3 — Avatar realism | Audio-timed visemes, expression/blink ownership, gesture transitions | Lip-sync drift measured; graceful fallback on procedural avatar |
| 4 — Brain and execution | ORIN execution record, idempotency, approval-bound payloads, MCP/skill health | Approved tool invokes once; denied/unknown tool never executes |
| 5 — Memory and proactivity | Provenance, confidence, retention, durable event inbox and timers | Crash/restart test proves no lost or duplicate work |
| 6 — Agent and observability UX | Real agent/task graph, traces, audit, resource panel and change feed | UI values map to backend events and persisted records |
| 7 — Performance and release | Device profiling, lazy assets, resource budgets, security and full E2E | ECO baseline and high tier both pass measured budgets |

## 8. Immediate implementation checklist

- [x] Keep existing R3F and CSS engine; add state-specific stage effects without a new dependency.
- [x] Add listening meter driven by the existing audio-level value.
- [x] Align human-voice capability map and benchmark target to Hinglish + Urdu.
- [x] Update voice and requirement documentation.
- [ ] Run human-voice regression tests in CI.
- [ ] Run frontend production build and inspect actual browser rendering.
- [ ] Add deterministic barge-in cancellation tests.
- [ ] Add Urdu-script + Roman-Urdu + Hinglish consented benchmark fixtures.
- [ ] Replace sine-wave mouth approximation with timestamped visemes.
- [ ] Wire task/agent visual graph to real ORIN execution events.
- [ ] Measure memory, CPU, FPS and startup time on the user's Windows hardware.

## 9. Source links

All candidate repositories are linked inline above. Core sources discovered in the research pass:
- https://github.com/huggingface/speech-to-speech
- https://github.com/streamcoreai/streamcore-server
- https://github.com/Rktim/Boddi
- https://github.com/katipally/openlive
- https://github.com/khaledalam/avatoon
- https://github.com/interviewflowai/talking-avatar
- https://github.com/mustache-dev/Three-VFX
- https://github.com/reifier-k/nachi
- https://github.com/ShenSeanChen/waku-agent
- https://github.com/udgamlabs/shruti
- https://github.com/DeveloperSarim/roman-urdu-speech-to-text
- https://github.com/AI4Bharat/IndicConformerASR
- https://github.com/Loudness-ai/urdu-sukhan-asr
- https://github.com/harrrshall/hinglish-tts

# AYAT - 92 Capability Roadmap (recovered)

> Recovered verbatim from `AYAT-by-google/src/data/phases92.ts` (92 seeds, 2026-12-13 audit).
> Original AYAT status is preserved; `Unified status` maps it to Mark-LVIII evidence (2026-12-14).
> Rule: a phase is DONE only with executable evidence in Mark-LVIII. Headings alone prove nothing.


## Phases 1-5 - Core Foundation

### Phase 1: AYAT Core Application Foundation
- Original requirement: Single authoritative Python runtime bootstrap, lifecycle, and config loading.
- AYAT-by-google relevance: Partial pattern; integration intent: Keep AYAT Python app authoritative; expose health/status over loopback gateway.
- Original status: Existing / needs audit | Studio screen: Command Center & Connection Mode | Evidence claimed: AYAT repo baseline + Studio gateway contract
- Known limitation: Requires local Windows AYAT daemon for live Mode A verification.
- **Unified status: PARTIAL** (re-verify in Mark-LVIII before DONE)

### Phase 2: Unified AI Intelligence Engine
- Original requirement: Single brain orchestration across conversation, reasoning, tools, and memory.
- AYAT-by-google relevance: Partial pattern; integration intent: Connect Studio UI to AYAT brain plus multi-provider capability router.
- Original status: In progress | Studio screen: Provider Hub & Conversation | Evidence claimed: Unified capability router + unit tests
- Known limitation: Cloud preview runs gateway tests only; local AYAT runtime stays authoritative.
- **Unified status: PARTIAL** (re-verify in Mark-LVIII before DONE)

### Phase 3: Voice Input, Speech Recognition and Audio Foundation
- Original requirement: Low-latency microphone capture, Silero VAD, and Hinglish/Urdu ASR pipeline.
- AYAT-by-google relevance: Direct adaptation; integration intent: Preserve Silero VAD defaults (0.5 / 250ms / 700ms / 30s) and faster-whisper/Groq Whisper.
- Original status: Prototype only | Studio screen: Voice Laboratory | Evidence claimed: Opt-in browser Web Audio RMS meter + VAD config validator
- Known limitation: Windows WASAPI / hardware loopback acoustic verification still required locally.
- **Unified status: PROTOTYPE** (re-verify in Mark-LVIII before DONE)

### Phase 4: AYAT Identity, Personality and Emotion Model
- Original requirement: Transparent personal companion persona with safe emotional boundaries.
- AYAT-by-google relevance: AYAT unique; integration intent: Expose editable persona sliders with mandatory transparent AI notice.
- Original status: Implemented / unverified | Studio screen: Companion & Avatar | Evidence claimed: Persona studio state & transparent disclosure lock
- Known limitation: Needs synchronization with AYAT Python persona store when connected.
- **Unified status: PARTIAL** (re-verify in Mark-LVIII before DONE)

### Phase 5: Long-Term Memory and User Context Foundation
- Original requirement: Structured personal memory with provenance, confidence, and secret exclusion.
- AYAT-by-google relevance: AYAT unique; integration intent: Control UI for search, inspect, correct, delete, export; AYAT retains DB authority.
- Original status: Implemented / unverified | Studio screen: Memory Center | Evidence claimed: Memory inspector, provenance fields, export contract
- Known limitation: No browser/Firebase duplication of private memory store.
- **Unified status: PARTIAL** (re-verify in Mark-LVIII before DONE)


## Phases 6-10 - Companion Experience

### Phase 6: Natural Conversation and Turn-Taking
- Original requirement: Streaming turns, true barge-in cancellation, and bilingual Hinglish/Urdu fluency.
- AYAT-by-google relevance: Direct adaptation; integration intent: Implement canonical barge-in state machine (speaking -> interrupting -> listening).
- Original status: Tested | Studio screen: Conversation & Voice Lab | Evidence claimed: Unit-tested voice state transitions & Hinglish/Urdu contract guard
- Known limitation: Full acoustic echo cancellation requires local Windows hardware soak test.
- **Unified status: PARTIAL** (re-verify in Mark-LVIII before DONE)

### Phase 7: Companion Emotion and Behavioral Expression
- Original requirement: Visual and vocal expression cues synchronized to assistant runtime state.
- AYAT-by-google relevance: Partial pattern; integration intent: Drive VXE orb/avatar expression from single canonical assistant state.
- Original status: Implemented / unverified | Studio screen: Companion & Avatar / VXE Core | Evidence claimed: VXE Canvas expression & state rendering
- Known limitation: Requires live AYAT emotion telemetry events for real-time modulation.
- **Unified status: PARTIAL** (re-verify in Mark-LVIII before DONE)

### Phase 8: Natural Speech Generation and Voice Identity
- Original requirement: Hinglish and Urdu TTS via Piper Urdu, Edge TTS, VEXYL, and optional Sarvam.
- AYAT-by-google relevance: AYAT unique; integration intent: Enforce Hinglish + Urdu only spoken language contract; never silent English/Hindi-only fallback.
- Original status: Implemented / unverified | Studio screen: Voice Laboratory | Evidence claimed: Language contract validator + Urdu/Hinglish test phrases
- Known limitation: Actual Piper ONNX & Edge TTS audio playback verified only on local host.
- **Unified status: PARTIAL** (re-verify in Mark-LVIII before DONE)

### Phase 9: Avatar, Face and Visual Presence Foundation
- Original requirement: Clean dark-first companion orb/avatar visual presence with restrained glow.
- AYAT-by-google relevance: Direct adaptation; integration intent: Build unified HTML5 Canvas VXE orb with multiple presentation modes and reduced motion.
- Original status: Implemented / unverified | Studio screen: Command Center & Appearance Studio | Evidence claimed: Canvas VXE orb verified in browser inspection
- Known limitation: High-poly 3D lip-sync reserved for local desktop GPU profile.
- **Unified status: PARTIAL** (re-verify in Mark-LVIII before DONE)

### Phase 10: Companion Presence and Proactive Interaction
- Original requirement: Opt-in check-ins, quiet hours, and non-intrusive status notifications.
- AYAT-by-google relevance: AYAT unique; integration intent: Configure quiet hours and notification tiers in Companion & Phone screens.
- Original status: Prototype only | Studio screen: Companion & Phone Center | Evidence claimed: Proactive toggle & notification category controls
- Known limitation: Live background scheduler resides in AYAT Python runtime.
- **Unified status: PROTOTYPE** (re-verify in Mark-LVIII before DONE)


## Phases 11-15 - Intelligence & Planning

### Phase 11: Research and Web Intelligence
- Original requirement: Structured multi-source research with credibility scoring, quotes, and contradictions.
- AYAT-by-google relevance: Partial pattern; integration intent: Dedicated Research Center with evidence cards, citations, and export.
- Original status: Implemented / unverified | Studio screen: Research Center | Evidence claimed: Research session viewer & contradiction flags
- Known limitation: Live web crawling executes inside AYAT runtime or grounded search provider.
- **Unified status: PARTIAL** (re-verify in Mark-LVIII before DONE)

### Phase 12: Reasoning, Planning and Task Decomposition
- Original requirement: Multi-step plan generation with inspectable checkpoints and re-steering.
- AYAT-by-google relevance: Direct adaptation; integration intent: Expose plan steps, progress, and checkpoint controls in Task Center.
- Original status: Implemented / unverified | Studio screen: Task Center | Evidence claimed: Task lifecycle state model & checkpoint UI
- Known limitation: Autonomous execution requires active local AYAT runtime.
- **Unified status: PARTIAL** (re-verify in Mark-LVIII before DONE)

### Phase 13: Tool and Function-Calling Foundation
- Original requirement: Typed tool registry with permission tiers and dry-run testing.
- AYAT-by-google relevance: Direct adaptation; integration intent: Unified Tools, Skills & MCP Center with permission tier labeling.
- Original status: Implemented / unverified | Studio screen: Tools, Skills & MCP Center | Evidence claimed: Typed ToolManifest contract & filterable registry
- Known limitation: Live tool invocation blocked in Disconnected/Sample mode by design.
- **Unified status: PARTIAL** (re-verify in Mark-LVIII before DONE)

### Phase 14: Multi-Agent and Specialist Workforce
- Original requirement: Role-bounded specialist execution coordinated under AYAT single brain.
- AYAT-by-google relevance: Partial pattern; integration intent: Track specialist agents without splitting identity or memory authority.
- Original status: Prototype only | Studio screen: Task Center & Developer Workforce | Evidence claimed: Specialist assignment display & role separation
- Known limitation: Runtime multi-agent dispatch executes in Python backend.
- **Unified status: PROTOTYPE** (re-verify in Mark-LVIII before DONE)

### Phase 15: Knowledge Retrieval and Context Assembly
- Original requirement: Local-first retrieval with provenance citations attached to turns.
- AYAT-by-google relevance: AYAT unique; integration intent: Show memory/document provenance references directly on conversation turns.
- Original status: Implemented / unverified | Studio screen: Conversation & Memory Center | Evidence claimed: Memory citation chips & search filter
- Known limitation: Local SQLite FTS5 / vector index remains on AYAT host.
- **Unified status: PARTIAL** (re-verify in Mark-LVIII before DONE)


## Phases 16-20 - Autonomy & Trust

### Phase 16: Task and Workflow Automation Engine
- Original requirement: Resumable, checkpointed autonomous tasks with pause/cancel/re-steer.
- AYAT-by-google relevance: Direct adaptation; integration intent: Full lifecycle monitoring (queued, planning, running, waiting permission, paused).
- Original status: Implemented / unverified | Studio screen: Task Center | Evidence claimed: Interactive task controls & approval integration
- Known limitation: Persistent execution loop runs inside local AYAT engine.
- **Unified status: PARTIAL** (re-verify in Mark-LVIII before DONE)

### Phase 17: Computer-Use and Desktop Automation Foundation
- Original requirement: Safe window/app management with explicit approvals and emergency stop.
- AYAT-by-google relevance: Direct adaptation; integration intent: Desktop Control Center with monitor layout, approval queue, and kill switch.
- Original status: Prototype only | Studio screen: Desktop & Computer Control | Evidence claimed: Emergency stop gate & window state contract
- Known limitation: Requires Windows UIA / desktop host; never simulated as real execution.
- **Unified status: PROTOTYPE** (re-verify in Mark-LVIII before DONE)

### Phase 18: Integrations and External Services Foundation
- Original requirement: Official API connectors with least-privilege scopes and draft-before-send.
- AYAT-by-google relevance: Partial pattern; integration intent: Integration Center with real GitHub/Gemini/provider probes and draft confirmation.
- Original status: In progress | Studio screen: Integration Center & Provider Hub | Evidence claimed: Server-side official REST adapters & scope disclosure
- Known limitation: User OAuth tokens for Gmail/WhatsApp/Telegram require host configuration.
- **Unified status: PARTIAL** (re-verify in Mark-LVIII before DONE)

### Phase 19: Security, Privacy and Trust Foundation
- Original requirement: Capability matrix, explicit confirmation gates, audit logs, and zero browser secrets.
- AYAT-by-google relevance: Direct adaptation; integration intent: Server-only env credentials, secret redaction tests, and global approval modal.
- Original status: Tested | Studio screen: Permissions & Security Center | Evidence claimed: Secret redaction & approval gate unit tests + security headers
- Known limitation: OS keyring verification requires local Windows deployment.
- **Unified status: PARTIAL** (re-verify in Mark-LVIII before DONE)

### Phase 20: Configuration, Settings and User Control Center
- Original requirement: Unified visual studio for runtime, appearance, voice, and provider settings.
- AYAT-by-google relevance: Direct adaptation; integration intent: Full AYAT Studio console with command palette and responsive layout.
- Original status: Implemented / unverified | Studio screen: All Studio Screens | Evidence claimed: Appearance persistence + gateway config validation API
- Known limitation: Full bi-directional sync activates in Mode A (Local AYAT).
- **Unified status: PARTIAL** (re-verify in Mark-LVIII before DONE)


## Phases 21-33 - Expanded Architecture

### Phase 21: Multimodal Perception and Understanding
- Original requirement: Unified vision, audio, and document context routing across providers.
- AYAT-by-google relevance: Partial pattern; integration intent: Route multimodal workloads to Gemini / NVIDIA NIM via capability router.
- Original status: In progress | Studio screen: Provider Hub | Evidence claimed: Capability-based router with vision/multimodal tags
- Known limitation: Camera/screen capture frames require local host permissions.
- **Unified status: PARTIAL** (re-verify in Mark-LVIII before DONE)

### Phase 22: Vision, OCR and Scene Understanding
- Original requirement: Screen/image OCR and grounded scene descriptions with opt-in capture.
- AYAT-by-google relevance: Partial pattern; integration intent: Capability routing to vision providers and explicit capture indicators.
- Original status: Not started | Studio screen: Provider Hub & Desktop Control | Evidence claimed: Planned capability contract
- Known limitation: Awaiting local Windows screen/camera capture bridge.
- **Unified status: NOT_STARTED** (re-verify in Mark-LVIII before DONE)

### Phase 23: Wake Word and Hands-Free Activation
- Original requirement: Local openWakeWord sensitivity tuning with opt-in mic indicators.
- AYAT-by-google relevance: Direct adaptation; integration intent: Wake-word toggle, phrase, and sensitivity controls in Voice Lab.
- Original status: Prototype only | Studio screen: Voice Laboratory | Evidence claimed: Config schema & UI controls
- Known limitation: Requires local openWakeWord Python loop on host machine.
- **Unified status: PROTOTYPE** (re-verify in Mark-LVIII before DONE)

### Phase 24: Real-Time Event Bus and Reactive Runtime
- Original requirement: Canonical typed event envelopes over SSE/WebSocket with deduplication.
- AYAT-by-google relevance: Direct adaptation; integration intent: Gateway SSE stream `/api/gateway/events` + client envelope deduplicator.
- Original status: Tested | Studio screen: Command Center & Audit Log | Evidence claimed: SSE gateway endpoint + deduplication unit tests
- Known limitation: Local AYAT runtime event bridge activates in Mode A/B.
- **Unified status: PARTIAL** (re-verify in Mark-LVIII before DONE)

### Phase 25: Notifications, Reminders and Personal Scheduling
- Original requirement: Categorized alerts across desktop and paired mobile devices.
- AYAT-by-google relevance: AYAT unique; integration intent: Notification preferences, test ping contract, and quiet hours.
- Original status: Prototype only | Studio screen: Phone & Devices / Command Center | Evidence claimed: Categorized alert feed & test contract
- Known limitation: Background push dispatch requires local AYAT scheduler.
- **Unified status: PROTOTYPE** (re-verify in Mark-LVIII before DONE)

### Phase 26: Personal Productivity and Knowledge Workspace
- Original requirement: Consolidated workspace linking tasks, research reports, and memory.
- AYAT-by-google relevance: AYAT unique; integration intent: Cross-linked Command Center, Tasks, Research, and Memory screens.
- Original status: Implemented / unverified | Studio screen: Command Center / Research / Tasks | Evidence claimed: Unified Studio navigation & command palette
- Known limitation: Live file indexing requires local host access.
- **Unified status: PARTIAL** (re-verify in Mark-LVIII before DONE)

### Phase 27: Plugin, Skill and MCP Ecosystem
- Original requirement: Discover, inspect, enable, test, and audit MCP servers and AYAT skills.
- AYAT-by-google relevance: Direct adaptation; integration intent: Tools, Skills & MCP Center with protocol, license, and permission tags.
- Original status: Implemented / unverified | Studio screen: Tools, Skills & MCP Center | Evidence claimed: MCP & skill manifest UI + filter/toggle controls
- Known limitation: Live MCP stdio process launch requires local AYAT runtime.
- **Unified status: PARTIAL** (re-verify in Mark-LVIII before DONE)

### Phase 28: Model Routing, Local Models and Provider Resilience
- Original requirement: Capability-based automatic provider selection, failover, retries, and rate limits.
- AYAT-by-google relevance: Direct adaptation; integration intent: Unified Server-Side Multi-Provider Registry & Capability Router (Gemini, Groq, OpenRouter, DeepSeek, NVIDIA, HF, Sarvam).
- Original status: Tested | Studio screen: Provider Hub & Gateway Server | Evidence claimed: Live `/api/providers` & capability router unit tests
- Known limitation: Individual providers stay `not_configured` until secrets are set in env.
- **Unified status: PARTIAL** (re-verify in Mark-LVIII before DONE)

### Phase 29: Speech Quality, Pronunciation and Language Intelligence
- Original requirement: Natural Hinglish code-switching and Urdu script / Roman Urdu accuracy.
- AYAT-by-google relevance: AYAT unique; integration intent: Strict Hinglish/Urdu language guard and curated pronunciation test deck.
- Original status: Tested | Studio screen: Voice Laboratory | Evidence claimed: Unit-tested spoken-language validator rejecting non-Hinglish/Urdu modes
- Known limitation: Acoustic MOS scoring requires local Windows audio hardware tests.
- **Unified status: PARTIAL** (re-verify in Mark-LVIII before DONE)

### Phase 30: Avatar, 3D Interface and Visual Effects Engine
- Original requirement: Audio-reactive VXE Canvas orb, telemetry accents, and reduced-motion discipline.
- AYAT-by-google relevance: Direct adaptation; integration intent: Single VXE orb component subscribing to canonical voice/system state.
- Original status: Implemented / unverified | Studio screen: Command Center / Appearance / Companion | Evidence claimed: VXE Canvas component with hidden-tab pause & reduced motion
- Known limitation: WebGL/3D avatar pack deferred to keep web studio lightweight.
- **Unified status: PARTIAL** (re-verify in Mark-LVIII before DONE)

### Phase 31: System Monitoring, Diagnostics and Self-Healing
- Original requirement: Hardware metrics, service health, error inbox, and bounded repair tiers 0–3.
- AYAT-by-google relevance: Partial pattern; integration intent: Hardware Center + Updates & Reliability supervisor dashboard.
- Original status: Implemented / unverified | Studio screen: Hardware & Updates Screens | Evidence claimed: Gateway health + bounded repair tier documentation
- Known limitation: Live CPU/GPU/process recovery runs in local Windows supervisor.
- **Unified status: PARTIAL** (re-verify in Mark-LVIII before DONE)

### Phase 32: Multi-Device, Remote Access and Synchronization
- Original requirement: Secure paired remote access via outbound HTTPS/WSS relay with device revocation.
- AYAT-by-google relevance: AYAT unique; integration intent: Mode B pairing workflow, QR challenge view, and instant session revoke.
- Original status: Prototype only | Studio screen: Phone & Devices / Connection Modal | Evidence claimed: Pairing contract & revocation approval flow
- Known limitation: Requires self-hosted/paired relay deployment for remote access.
- **Unified status: PROTOTYPE** (re-verify in Mark-LVIII before DONE)

### Phase 33: Self-Engineering, Repository Intelligence and Continuous Improvement
- Original requirement: Daily repo scouting, ADRs, and human-approved upgrade proposals.
- AYAT-by-google relevance: Partial pattern; integration intent: Daily Intelligence + Developer Workforce screens with GitHub API probe.
- Original status: Implemented / unverified | Studio screen: Daily Intelligence & Developer Workforce | Evidence claimed: Proposal approve/defer/reject workflow (no silent installs)
- Known limitation: Automated PR execution remains strictly human-gated.
- **Unified status: PARTIAL** (re-verify in Mark-LVIII before DONE)


## Phases 34-60 - Universal Capabilities

### Phase 34: AYAT Universal Travel, Navigation & Location Intelligence
- Original requirement: Trip planning, routing, and location context with explicit location privacy.
- AYAT-by-google relevance: AYAT unique; integration intent: Surface via Research & Integrations when location connector is opted in.
- Original status: Not started | Studio screen: Integrations & Research | Evidence claimed: Tracked in 92-phase roadmap
- Known limitation: Requires opt-in Maps/location provider configuration.
- **Unified status: NOT_STARTED** (re-verify in Mark-LVIII before DONE)

### Phase 35: AYAT Universal News, Knowledge & Situational Awareness Engine
- Original requirement: Source-verified briefings with publication dates and contradiction checks.
- AYAT-by-google relevance: AYAT unique; integration intent: Powered by Research Center citations and Daily Intelligence feed.
- Original status: Prototype only | Studio screen: Research & Daily Intelligence | Evidence claimed: Citation & date-stamped source structure
- Known limitation: Live scheduled news digest runs on local AYAT scheduler.
- **Unified status: PROTOTYPE** (re-verify in Mark-LVIII before DONE)

### Phase 36: Emergency Response & Personal Safety
- Original requirement: Emergency lock, kill switch, and transparent safety escalation boundaries.
- AYAT-by-google relevance: AYAT unique; integration intent: Global Emergency Stop / Lock actions with audit trail.
- Original status: Implemented / unverified | Studio screen: Desktop Control & Security Center | Evidence claimed: Emergency lock action & approval audit entry
- Known limitation: Real emergency calling/SMS requires native mobile/host integration.
- **Unified status: PARTIAL** (re-verify in Mark-LVIII before DONE)

### Phase 37: Home/Work Productivity
- Original requirement: Focused routines, briefs, and task tracking across work/personal modes.
- AYAT-by-google relevance: AYAT unique; integration intent: Supported via Task Center and Command Center quick actions.
- Original status: Prototype only | Studio screen: Command Center & Task Center | Evidence claimed: Task workflow UI
- Known limitation: Calendar/reminder daemon lives in local AYAT runtime.
- **Unified status: PROTOTYPE** (re-verify in Mark-LVIII before DONE)

### Phase 38: File & Document Intelligence
- Original requirement: Local document indexing, summarization, and citation extraction.
- AYAT-by-google relevance: Partial pattern; integration intent: Memory & Research provenance references for local files.
- Original status: Not started | Studio screen: Research & Memory Center | Evidence claimed: Roadmap contract defined
- Known limitation: Local filesystem scanning restricted to Windows AYAT host.
- **Unified status: NOT_STARTED** (re-verify in Mark-LVIII before DONE)

### Phase 39: Email/Inbox Intelligence
- Original requirement: Official Gmail OAuth drafts, summaries, and mandatory send confirmation.
- AYAT-by-google relevance: Partial pattern; integration intent: Connector status, scope disclosure, and approval gate before send.
- Original status: Prototype only | Studio screen: Integration Center | Evidence claimed: Official Gmail connector card & approval modal
- Known limitation: Requires Google OAuth consent setup on local AYAT host.
- **Unified status: PROTOTYPE** (re-verify in Mark-LVIII before DONE)

### Phase 40: Calendar/Scheduling
- Original requirement: Official Google Calendar read/propose events with conflict detection.
- AYAT-by-google relevance: Partial pattern; integration intent: Calendar connector status and scheduling scope visibility.
- Original status: Prototype only | Studio screen: Integration Center | Evidence claimed: Scope contract & confirmation gate
- Known limitation: Requires Google Calendar OAuth tokens.
- **Unified status: PROTOTYPE** (re-verify in Mark-LVIII before DONE)

### Phase 41: Social Media
- Original requirement: Drafting and policy-compliant publishing strictly behind manual confirmation.
- AYAT-by-google relevance: Reference only; integration intent: Consequential external publishing gated by Permissions Center.
- Original status: Not started | Studio screen: Permissions & Integrations | Evidence claimed: External publish approval policy enforced
- Known limitation: No autonomous posting permitted without explicit approval.
- **Unified status: NOT_STARTED** (re-verify in Mark-LVIII before DONE)

### Phase 42: Content/Marketing
- Original requirement: Structured content research and campaign drafts.
- AYAT-by-google relevance: Reference only; integration intent: Supported through Research Center and LLM provider routing.
- Original status: Not started | Studio screen: Research Center | Evidence claimed: Research & export workflow
- Known limitation: Domain templates planned in future iteration.
- **Unified status: NOT_STARTED** (re-verify in Mark-LVIII before DONE)

### Phase 43: Ecommerce/Marketplace
- Original requirement: Price/product comparison with strict prohibition on unapproved purchases.
- AYAT-by-google relevance: Reference only; integration intent: Purchases/payments hard-gated in Permission Matrix.
- Original status: Not started | Studio screen: Permissions & Security | Evidence claimed: Irreversible payment approval gate defined
- Known limitation: No automated checkout allowed.
- **Unified status: NOT_STARTED** (re-verify in Mark-LVIII before DONE)

### Phase 44: Coding/App Development
- Original requirement: Repo analysis, code generation via DeepSeek/Gemini/OpenRouter, and GitHub checks.
- AYAT-by-google relevance: Partial pattern; integration intent: Developer Workforce screen + live GitHub REST API connector.
- Original status: In progress | Studio screen: Developer Workforce & Provider Hub | Evidence claimed: GitHub API server probe + DeepSeek/OpenRouter routing
- Known limitation: Local worktree/git operations run on developer machine.
- **Unified status: PARTIAL** (re-verify in Mark-LVIII before DONE)

### Phase 45: Data/Analytics
- Original requirement: Structured metrics analysis, CSV/JSON summaries, and audit exports.
- AYAT-by-google relevance: Reference only; integration intent: JSON/Markdown report exports in Research, Memory, and Phase Tracker.
- Original status: Prototype only | Studio screen: Phase Tracker & Research | Evidence claimed: Client-side structured export
- Known limitation: Heavy Python/pandas execution stays on AYAT host.
- **Unified status: PROTOTYPE** (re-verify in Mark-LVIII before DONE)

### Phase 46: Education/Research
- Original requirement: Deep study plans, verified citations, and bilingual Hinglish/Urdu explanations.
- AYAT-by-google relevance: AYAT unique; integration intent: Research Center + Hinglish/Urdu conversation support.
- Original status: Prototype only | Studio screen: Research & Conversation | Evidence claimed: Evidence synthesis layout
- Known limitation: Full interactive study sessions run via live LLM providers.
- **Unified status: PROTOTYPE** (re-verify in Mark-LVIII before DONE)

### Phase 47: Smart Search/Personal Knowledge
- Original requirement: Unified search across tasks, phases, tools, providers, and memory.
- AYAT-by-google relevance: AYAT unique; integration intent: Global Command Palette (Ctrl+K) + Memory Center search.
- Original status: Implemented / unverified | Studio screen: Command Palette & Memory | Evidence claimed: Keyboard-accessible Ctrl+K instant search
- Known limitation: Full local document full-text search requires Mode A.
- **Unified status: PARTIAL** (re-verify in Mark-LVIII before DONE)

### Phase 48: Creative/Media Studio
- Original requirement: Media playback coordination and visual workspace customization.
- AYAT-by-google relevance: Reference only; integration intent: Media & Multi-Display + Appearance Studio.
- Original status: Prototype only | Studio screen: Media & Appearance Screens | Evidence claimed: Appearance customization & cinema controls
- Known limitation: Local media rendering stays on host hardware.
- **Unified status: PROTOTYPE** (re-verify in Mark-LVIII before DONE)

### Phase 49: Devices/Peripherals
- Original requirement: Audio I/O, camera, display, and paired phone inventory.
- AYAT-by-google relevance: Partial pattern; integration intent: Hardware & System Center + Phone & Devices screen.
- Original status: Prototype only | Studio screen: Hardware & Phone Screens | Evidence claimed: Device inventory & browser mic enumeration
- Known limitation: Full USB/peripheral enumeration requires Windows host.
- **Unified status: PROTOTYPE** (re-verify in Mark-LVIII before DONE)

### Phase 50: Desktop/OS Control
- Original requirement: Window focus, snapping, app launching, and kill switch with approvals.
- AYAT-by-google relevance: Direct adaptation; integration intent: Desktop & Computer Control Center.
- Original status: Prototype only | Studio screen: Desktop & Computer Control | Evidence claimed: Monitor/window UI & emergency stop gate
- Known limitation: Real OS actions execute exclusively on authenticated local Windows host.
- **Unified status: PROTOTYPE** (re-verify in Mark-LVIII before DONE)

### Phase 51: Browser
- Original requirement: Audited browser automation and safe official URL handling.
- AYAT-by-google relevance: Partial pattern; integration intent: Tracked under Tools/MCP with explicit approval for external actions.
- Original status: Not started | Studio screen: Tools, Skills & MCP Center | Evidence claimed: Permission tiering defined
- Known limitation: Local Playwright/browser bridge lives in Python runtime.
- **Unified status: NOT_STARTED** (re-verify in Mark-LVIII before DONE)

### Phase 52: Integrations/Accounts
- Original requirement: Unified status, token scope audit, and instant revocation across accounts.
- AYAT-by-google relevance: Partial pattern; integration intent: Integration Center + API & Credential Center.
- Original status: In progress | Studio screen: Integrations & Credentials | Evidence claimed: Server-side env status & GitHub/Provider probes
- Known limitation: External OAuth user accounts require host OAuth setup.
- **Unified status: PARTIAL** (re-verify in Mark-LVIII before DONE)

### Phase 53: Agent Marketplace
- Original requirement: Curated, license-checked tools, MCP servers, and AYAT skills.
- AYAT-by-google relevance: Reference only; integration intent: Tools, Skills & MCP Center + Daily Intelligence proposals.
- Original status: Prototype only | Studio screen: Tools & Daily Intelligence | Evidence claimed: License & compatibility metadata
- Known limitation: No silent third-party package installation allowed.
- **Unified status: PROTOTYPE** (re-verify in Mark-LVIII before DONE)

### Phase 54: Personalization/Companion
- Original requirement: Warmth, formality, verbosity, and visual appearance tuning.
- AYAT-by-google relevance: AYAT unique; integration intent: Companion & Avatar + Appearance Studio (localStorage UI prefs).
- Original status: Implemented / unverified | Studio screen: Companion & Appearance | Evidence claimed: Live UI customization & persistence
- Known limitation: Deep behavioral memory tuning syncs via local AYAT runtime.
- **Unified status: PARTIAL** (re-verify in Mark-LVIII before DONE)

### Phase 55: Voice/Conversation
- Original requirement: Full voice diagnostics, barge-in controls, and live conversation history.
- AYAT-by-google relevance: Direct adaptation; integration intent: Conversation + Voice Laboratory screens.
- Original status: Implemented / unverified | Studio screen: Conversation & Voice Lab | Evidence claimed: Voice state simulator + opt-in mic level test
- Known limitation: Requires local Windows acoustic loop for end-to-end audio validation.
- **Unified status: PARTIAL** (re-verify in Mark-LVIII before DONE)

### Phase 56: Avatar/Visual
- Original requirement: Configurable orb/avatar layouts, accents, glow, and reduced-motion controls.
- AYAT-by-google relevance: Direct adaptation; integration intent: Appearance Studio + VXE Core.
- Original status: Implemented / unverified | Studio screen: Appearance Studio | Evidence claimed: Live theme/orb switching & reduced-motion enforcement
- Known limitation: Custom 3D avatar meshes deferred to desktop GPU tier.
- **Unified status: PARTIAL** (re-verify in Mark-LVIII before DONE)

### Phase 57: Autonomous Research/Self-Improvement
- Original requirement: Scheduled daily discovery of better models, tools, and security advisories.
- AYAT-by-google relevance: AYAT unique; integration intent: Daily Intelligence & Research screen with human review queue.
- Original status: Implemented / unverified | Studio screen: Daily Intelligence | Evidence claimed: Approve/defer/reject review workflow
- Known limitation: Automated nightly runner executes on host scheduler.
- **Unified status: PARTIAL** (re-verify in Mark-LVIII before DONE)

### Phase 58: Automation/Workflow
- Original requirement: Rule-based and task-based workflows with checkpoint recovery.
- AYAT-by-google relevance: Partial pattern; integration intent: Task Center checkpoints and pause/resume controls.
- Original status: Prototype only | Studio screen: Task Center | Evidence claimed: Checkpoint state contract
- Known limitation: Background cron/trigger runner lives in AYAT backend.
- **Unified status: PROTOTYPE** (re-verify in Mark-LVIII before DONE)

### Phase 59: Security/Privacy/Trust
- Original requirement: Least-privilege permissions, audit trail, secret redaction, and emergency lock.
- AYAT-by-google relevance: Direct adaptation; integration intent: Permissions & Security Center + server-side security hardening.
- Original status: Tested | Studio screen: Permissions & Security | Evidence claimed: Unit-tested secret redaction, SSRF guard, and approval gates
- Known limitation: Host firewall/keyring audits occur during Windows deployment.
- **Unified status: PARTIAL** (re-verify in Mark-LVIII before DONE)

### Phase 60: Multi-Device/Portable
- Original requirement: Responsive mobile/tablet PWA layout + secure paired remote access model.
- AYAT-by-google relevance: AYAT unique; integration intent: Responsive mobile drawer layout + Phone Pairing Center.
- Original status: Implemented / unverified | Studio screen: Responsive Shell & Phone Center | Evidence claimed: Verified at 390px mobile and 1440px desktop viewports
- Known limitation: Requires paired WSS relay for off-LAN access.
- **Unified status: PARTIAL** (re-verify in Mark-LVIII before DONE)


## Phases 61-75 - Integration & Launch

### Phase 61: Complete Architecture Integration
- Original requirement: Single authority across Python runtime, Integration Gateway, and React Studio.
- AYAT-by-google relevance: Direct adaptation; integration intent: Strict 3-layer separation documented in ARCHITECTURE.md and enforced in code.
- Original status: In progress | Studio screen: Gateway & Architecture Docs | Evidence claimed: Layered server.ts + typed ayatClient.ts + docs
- Known limitation: Live end-to-end integration test requires running local AYAT Python backend.
- **Unified status: PARTIAL** (re-verify in Mark-LVIII before DONE)

### Phase 62: Complete Frontend Restoration
- Original requirement: Modern dark-first responsive React + TypeScript control console covering all 21 screens.
- AYAT-by-google relevance: Direct adaptation; integration intent: Full AYAT Studio SPA with VXE core, command palette, and 22 views.
- Original status: Implemented / unverified | Studio screen: Entire Frontend Studio | Evidence claimed: All 21 screens + 92-phase tracker implemented
- Known limitation: Browser verification completed; live Mode A UI binding pending local host.
- **Unified status: PARTIAL** (re-verify in Mark-LVIII before DONE)

### Phase 63: Complete Backend Integration
- Original requirement: Typed REST + SSE Integration Gateway with multi-provider routing and health probes.
- AYAT-by-google relevance: Direct adaptation; integration intent: Express gateway in server.ts with strict validation and real provider adapters.
- Original status: In progress | Studio screen: Gateway Server (server.ts) | Evidence claimed: REST/SSE gateway + multi-provider health checks
- Known limitation: Local AYAT loopback proxy tested when host daemon runs locally.
- **Unified status: PARTIAL** (re-verify in Mark-LVIII before DONE)

### Phase 64: Complete Voice-to-Brain-to-Voice Loop
- Original requirement: Sub-second wake/VAD -> STT -> LLM -> Hinglish/Urdu TTS with true barge-in.
- AYAT-by-google relevance: Direct adaptation; integration intent: Voice state machine + Groq/Gemini/Silero/Piper pipeline contract.
- Original status: Prototype only | Studio screen: Voice Lab & Provider Hub | Evidence claimed: Barge-in state machine unit-tested
- Known limitation: Full hardware audio round-trip requires Windows microphone/speaker test.
- **Unified status: PROTOTYPE** (re-verify in Mark-LVIII before DONE)

### Phase 65: Complete Tool, MCP & API Execution
- Original requirement: Capability-routed API calls and audited MCP tool execution.
- AYAT-by-google relevance: Direct adaptation; integration intent: Unified API registry + Tools/MCP center with live provider test execution.
- Original status: In progress | Studio screen: Provider Hub & Tools Center | Evidence claimed: Real server-side provider probes + capability router
- Known limitation: Local MCP subprocesses require local AYAT runtime.
- **Unified status: PARTIAL** (re-verify in Mark-LVIII before DONE)

### Phase 66: Complete Memory & Personalization Integration
- Original requirement: Bi-directional sync with AYAT memory store and persona profile.
- AYAT-by-google relevance: AYAT unique; integration intent: Memory Center CRUD contract + Companion Persona Studio.
- Original status: Implemented / unverified | Studio screen: Memory & Companion Screens | Evidence claimed: Memory search/edit/delete/export UI
- Known limitation: Persistent personal DB remains in local AYAT SQLite/host store.
- **Unified status: PARTIAL** (re-verify in Mark-LVIII before DONE)

### Phase 67: Complete Computer-Use Integration
- Original requirement: Guarded desktop windowing, monitor routing, and emergency kill switch.
- AYAT-by-google relevance: Direct adaptation; integration intent: Desktop Control Center with mandatory approval workflow.
- Original status: Prototype only | Studio screen: Desktop & Computer Control | Evidence claimed: Approval-gated desktop action contract
- Known limitation: Requires local Windows desktop automation service.
- **Unified status: PROTOTYPE** (re-verify in Mark-LVIII before DONE)

### Phase 68: Complete Dashboard & Live Operations Center
- Original requirement: Real-time Command Center uniting VXE orb, tasks, providers, hardware, and events.
- AYAT-by-google relevance: Direct adaptation; integration intent: Command Center default home screen with live SSE heartbeat & sample toggle.
- Original status: Implemented / unverified | Studio screen: Command Center | Evidence claimed: Verified across desktop and mobile viewports
- Known limitation: Live hardware/runtime telemetry requires Mode A connection.
- **Unified status: PARTIAL** (re-verify in Mark-LVIII before DONE)

### Phase 69: Complete Performance & Lightweight Optimization
- Original requirement: Fast Vite bundle, paused off-tab canvas, reduced-motion, no Ollama requirement.
- AYAT-by-google relevance: Direct adaptation; integration intent: Lightweight HTML5 Canvas VXE, zero bloated 3D libs, Lite hardware profile.
- Original status: Implemented / unverified | Studio screen: VXE Core & Hardware Center | Evidence claimed: Build bundle & FPS/visibility-pause hooks
- Known limitation: Long-run RAM profiling requires Windows soak testing.
- **Unified status: PARTIAL** (re-verify in Mark-LVIII before DONE)

### Phase 70: Complete Testing & Quality Assurance
- Original requirement: Automated unit tests, TypeScript/lint checks, and Playwright browser verification.
- AYAT-by-google relevance: Direct adaptation; integration intent: node:test suite + compile/lint + Playwright visual audit.
- Original status: Tested | Studio screen: Test Suite & TEST_REPORT.md | Evidence claimed: Automated unit + build + browser verification logs
- Known limitation: Windows native audio/desktop hardware tests remain host-dependent.
- **Unified status: PARTIAL** (re-verify in Mark-LVIII before DONE)

### Phase 71: Complete Installation & Deployment
- Original requirement: Clear setup guides for local Windows host, gateway, and paired access.
- AYAT-by-google relevance: Partial pattern; integration intent: Documented in README.md and INTEGRATION_GUIDE.md.
- Original status: In progress | Studio screen: Documentation | Evidence claimed: Reproducible npm scripts & .env.example
- Known limitation: Windows installer/packaging lives in main AYAT Python repo.
- **Unified status: PARTIAL** (re-verify in Mark-LVIII before DONE)

### Phase 72: Complete Documentation & Developer Handoff
- Original requirement: All 9 architecture, API, security, feature, phase, test, and roadmap docs.
- AYAT-by-google relevance: AYAT unique; integration intent: Complete synchronized documentation suite in workspace.
- Original status: In progress | Studio screen: Docs Suite | Evidence claimed: 9 markdown deliverables generated from real code
- Known limitation: Continuously updated as local host phases verify.
- **Unified status: PARTIAL** (re-verify in Mark-LVIII before DONE)

### Phase 73: Complete GitHub & Release Management
- Original requirement: Official GitHub API integration, signed release verification, and branch hygiene.
- AYAT-by-google relevance: Partial pattern; integration intent: GitHub REST adapter in Provider Hub + Updates channel verification.
- Original status: In progress | Studio screen: Provider Hub & Updates Screen | Evidence claimed: Official GitHub API adapter (env-configured)
- Known limitation: Write/release actions require explicit human confirmation.
- **Unified status: PARTIAL** (re-verify in Mark-LVIII before DONE)

### Phase 74: Complete Real-World Acceptance Testing
- Original requirement: End-to-end verification on target Windows laptop with real mic, speakers, and display.
- AYAT-by-google relevance: AYAT unique; integration intent: Truthfully tracked as Blocked/Pending until executed on user Windows hardware.
- Original status: Blocked | Studio screen: Voice Lab & Phase Tracker | Evidence claimed: Hardware acceptance checklist prepared
- Known limitation: Cannot run Windows hardware acoustic/UIA acceptance inside cloud container.
- **Unified status: REVIEW** (re-verify in Mark-LVIII before DONE)

### Phase 75: FINAL AYAT COMPLETION & LAUNCH
- Original requirement: Full sign-off across core, voice, security, reliability, and acceptance gates.
- AYAT-by-google relevance: AYAT unique; integration intent: Remains non-complete until hardware acceptance and soak gates pass.
- Original status: Not started | Studio screen: Phase Tracker | Evidence claimed: Launch readiness gate checklist
- Known limitation: Requires Phases 74 and 85–89 hardware verification.
- **Unified status: NOT_STARTED** (re-verify in Mark-LVIII before DONE)


## Phases 76-92 - Cross-Cutting & Governance

### Phase 76: Hardware Profiler and Adaptive Capability Matrix
- Original requirement: Detect CPU/RAM/GPU/battery and adapt across Lite, Standard, High without forcing Ollama.
- AYAT-by-google relevance: AYAT unique; integration intent: Hardware & System Center with adaptive profile matrix and no-Ollama guarantee.
- Original status: Implemented / unverified | Studio screen: Hardware & System Center | Evidence claimed: Interactive Lite/Standard/High profile matrix
- Known limitation: Live WMI/GPU telemetry supplied by local Windows AYAT agent.
- **Unified status: PARTIAL** (re-verify in Mark-LVIII before DONE)

### Phase 77: Provider, API-Key, Voice and LLM Test Laboratory
- Original requirement: Unified provider testing, capability routing, quota visibility, and voice diagnostics.
- AYAT-by-google relevance: Direct adaptation; integration intent: Provider Hub + API Credential Vault Status + Voice Lab with real server tests.
- Original status: Tested | Studio screen: Provider Hub / Credentials / Voice Lab | Evidence claimed: Real `/api/providers/:id/test` + capability router tests
- Known limitation: Provider live pings succeed when corresponding secrets exist in server env.
- **Unified status: PARTIAL** (re-verify in Mark-LVIII before DONE)

### Phase 78: TV, Cinema, Display and Media Control Center
- Original requirement: Multi-display playback, official YouTube embed/browser fallback, and private mpv IPC.
- AYAT-by-google relevance: AYAT unique; integration intent: Media & Multi-Display screen with security note for local mpv IPC.
- Original status: Implemented / unverified | Studio screen: Media & Multi-Display | Evidence claimed: Display picker, cinema mode & audio routing controls
- Known limitation: Local mpv IPC and OS display switching execute on Windows host.
- **Unified status: PARTIAL** (re-verify in Mark-LVIII before DONE)

### Phase 79: Phone Pairing, Remote Control and Notifications
- Original requirement: QR/one-time challenge pairing, trust levels, remote-mic consent, and instant revoke.
- AYAT-by-google relevance: AYAT unique; integration intent: Phone & Devices screen with challenge flow and revocation gate.
- Original status: Implemented / unverified | Studio screen: Phone & Devices | Evidence claimed: Pairing challenge UI & instant revoke confirmation
- Known limitation: Requires outbound relay service for off-LAN mobile push.
- **Unified status: PARTIAL** (re-verify in Mark-LVIII before DONE)

### Phase 80: Backup, Restore and Disaster Recovery
- Original requirement: Encrypted snapshots, SHA-256 verification, restore previews, and restore drill logs.
- AYAT-by-google relevance: AYAT unique; integration intent: Backup & Recovery screen with credential re-link checklist.
- Original status: Implemented / unverified | Studio screen: Backup & Recovery | Evidence claimed: Snapshot integrity, restore preview & drill checklist
- Known limitation: Actual encrypted archive creation runs on local AYAT host.
- **Unified status: PARTIAL** (re-verify in Mark-LVIII before DONE)

### Phase 81: Automatic Repair and Recovery Supervisor
- Original requirement: Bounded repair tiers 0–3 with safe restart limits and error inbox.
- AYAT-by-google relevance: AYAT unique; integration intent: Updates & Reliability screen displaying Tier 0–3 repair policy and error inbox.
- Original status: Implemented / unverified | Studio screen: Updates & Reliability | Evidence claimed: Bounded repair tier policy matrix & diagnostics view
- Known limitation: Process watchdog runs locally in Python supervisor.
- **Unified status: PARTIAL** (re-verify in Mark-LVIII before DONE)

### Phase 82: Daily Autonomous Research and Improvement Scheduler
- Original requirement: Daily scouting of repos, models, advisories, and license changes for human review.
- AYAT-by-google relevance: AYAT unique; integration intent: Daily Intelligence screen with approve/defer/reject queue (no silent installs).
- Original status: Implemented / unverified | Studio screen: Daily Intelligence | Evidence claimed: Proposal scoring & human-approval review workflow
- Known limitation: Scheduled daily job runs inside local AYAT runtime.
- **Unified status: PARTIAL** (re-verify in Mark-LVIII before DONE)

### Phase 83: Secure Auto-Update, Release Channels and Rollback
- Original requirement: Stable/beta channels, SHA-256/signature verification, and one-click rollback history.
- AYAT-by-google relevance: AYAT unique; integration intent: Updates & Reliability screen with signature status and rollback confirmation.
- Original status: Implemented / unverified | Studio screen: Updates & Reliability | Evidence claimed: Channel selector, hash verification & rollback modal
- Known limitation: Binary/package swap executes strictly on host with signature check.
- **Unified status: PARTIAL** (re-verify in Mark-LVIII before DONE)

### Phase 84: Capability-Based Redundant Providers and Failover
- Original requirement: Automatic fallback chains across Gemini, Groq, OpenRouter, DeepSeek, NVIDIA, HF, Sarvam.
- AYAT-by-google relevance: Direct adaptation; integration intent: Implemented in server-side Provider Registry & `selectProviderForCapability` router.
- Original status: Tested | Studio screen: Provider Hub & Gateway Router | Evidence claimed: Unit-tested failover chain, priority ordering & cost optimization
- Known limitation: Live failover activates for all env-configured providers.
- **Unified status: PARTIAL** (re-verify in Mark-LVIII before DONE)

### Phase 85: Voice Quality, Listening and Hardware Acceptance Lab
- Original requirement: Structured verification of mic gain, Silero VAD, Hinglish/Urdu TTS, and barge-in latency.
- AYAT-by-google relevance: Direct adaptation; integration intent: Voice Laboratory explicitly separating UI simulation from Windows hardware evidence.
- Original status: Prototype only | Studio screen: Voice Laboratory | Evidence claimed: Opt-in Web Audio mic meter + Hinglish/Urdu phrase bench
- Known limitation: Real Windows hardware acceptance must be recorded on local laptop.
- **Unified status: PROTOTYPE** (re-verify in Mark-LVIII before DONE)

### Phase 86: Personal Operations and Official Connector Pack
- Original requirement: Gmail, Calendar, WhatsApp Business Cloud API, Telegram Bot API, and GitHub.
- AYAT-by-google relevance: Partial pattern; integration intent: Integration Center explicitly stating WhatsApp/Telegram official API policy limits.
- Original status: In progress | Studio screen: Integration Center | Evidence claimed: Official policy disclosures + live GitHub REST probe
- Known limitation: Messaging/email accounts require user OAuth/Business API setup.
- **Unified status: PARTIAL** (re-verify in Mark-LVIII before DONE)

### Phase 87: Permission, Trusted Device and Action Approval Center
- Original requirement: Tiered capability matrix, pending approval queue, trusted devices, and audit log.
- AYAT-by-google relevance: Direct adaptation; integration intent: Permissions & Security Center + global ApprovalModal for consequential actions.
- Original status: Tested | Studio screen: Permissions & Security | Evidence claimed: Unit-tested approval gate enforcement + interactive queue
- Known limitation: Persists full host audit trail when attached to Mode A runtime.
- **Unified status: PARTIAL** (re-verify in Mark-LVIII before DONE)

### Phase 88: Privacy, Data Portability and Retention Center
- Original requirement: Inspectable memory provenance, retention rules, secret exclusion, and JSON export.
- AYAT-by-google relevance: AYAT unique; integration intent: Memory Center retention controls & one-click JSON export.
- Original status: Implemented / unverified | Studio screen: Memory Center | Evidence claimed: Retention policy controls, export & secret exclusion audit
- Known limitation: Host database erasure runs on local AYAT SQLite store.
- **Unified status: PARTIAL** (re-verify in Mark-LVIII before DONE)

### Phase 89: Production Hardening, Soak Tests and Long-Run Reliability
- Original requirement: Rate limiting, security headers, SSRF protection, and long-run soak checklist.
- AYAT-by-google relevance: Direct adaptation; integration intent: Gateway rate limiter, security headers, strict URL validation, and soak tracker.
- Original status: In progress | Studio screen: Gateway Server & Reliability | Evidence claimed: Server security hardening + unit/browser verification
- Known limitation: Multi-hour Windows soak testing pending on target desktop hardware.
- **Unified status: PARTIAL** (re-verify in Mark-LVIII before DONE)

### Phase 90: AYAT Evolution Governance and Complete Delivery
- Original requirement: Single-authority governance, ADR tracking, and truthful 92-phase release sign-off.
- AYAT-by-google relevance: AYAT unique; integration intent: Complete 92-Phase Requirements Tracker with honest statuses & export.
- Original status: Implemented / unverified | Studio screen: 92-Phase Tracker & Docs | Evidence claimed: All 92 phases tracked with evidence and limitations
- Known limitation: Final delivery sign-off waits for local hardware acceptance.
- **Unified status: PARTIAL** (re-verify in Mark-LVIII before DONE)

### Phase 91: Optional Smart Home, IoT and Physical Environment Integration
- Original requirement: Optional read-only-by-default IoT status and strictly confirmed physical actions.
- AYAT-by-google relevance: Reference only; integration intent: Explicitly marked Optional; read-only default; disabled unless user opts in.
- Original status: Not started | Studio screen: Phase Tracker (Optional) | Evidence claimed: Marked optional with read-only default safeguard
- Known limitation: Optional phase — intentionally not activated by default.
- **Unified status: NOT_STARTED** (re-verify in Mark-LVIII before DONE)

### Phase 92: AI Coding-Agent Workforce, AYAT Skill Library and Build-Time Intelligence
- Original requirement: Developer-only build-time coding agents, 19 custom AYAT skills, worktrees, and ADRs.
- AYAT-by-google relevance: Partial pattern; integration intent: Developer & Agent Workforce screen; strictly build-time only, never a second runtime brain; never claims direct Claude Auto Mode control.
- Original status: Implemented / unverified | Studio screen: Developer & Agent Workforce | Evidence claimed: 19 AYAT skills catalog, ownership matrix & ADR log
- Known limitation: Build-time developer workspace only; requires local git repo for branch execution.
- **Unified status: PARTIAL** (re-verify in Mark-LVIII before DONE)

# AYAT shared coding-agent activity ledger

Append one factual entry for every meaningful coding-agent work session. This file is the durable handoff index; Git commits and PR diffs remain the source of truth for exact code.

## Active work at initialization

### 2026-12-09 — AYAT stabilization and agent interoperability
- Agent: ChatGPT GitHub coding workflow
- Branch: `fix/ayat-mainline-stabilization-20261209`
- PR: [#6 — AYAT stabilization: automation safety + lightweight reactive 3D](https://github.com/tarikk786786/ayat/pull/6)
- Base: `main` (inspect current merge base before continuing)
- Scope already present on this branch: automation payload validation/regression test, lightweight 3D/reduced-motion optimizations, reactive state styling and GitHub Actions quality workflow.
- This handoff addition: shared cross-agent rules, portable tool-specific entry points, change ledger and PR template.
- Verification status: repository edits were made through GitHub API; local Python tests, npm build and physical Windows audio/hardware checks have not been run by this workflow.
- Next action: inspect latest branch diff and run CI/local tests before marking PR ready. Do not merge without successful verification.

## New entries

Append below. Never report a check as passing unless its output was observed.


### 2026-12-09 — Shared multi-agent repository interoperability
- Agent/tool: ChatGPT GitHub coding workflow
- Branch: `fix/ayat-mainline-stabilization-20261209`
- PR: [#6](https://github.com/tarikk786786/ayat/pull/6) (open, draft, not merged)
- Base branch: `main`; base tree SHA observed at start: `1771e7a7151ea34ec264b8c90c91afba502deeda`
- Implementation head before this ledger append: `02dc26bd0ded0c94064e4a533896c84ee862a421`
- Changes: replaced conflicting root agent rules with one shared contract; added cross-agent handoff protocol and shared ledger; added Antigravity/Gemini, Claude Code and Cursor entry points; added a PR template; aligned the project bible with the spoken-language requirement.
- Changed paths: `AGENTS.md`, `ANTIGRAVITY_START_HERE.md`, `CLAUDE.md`, `GEMINI.md`, `.cursor/rules/ayat-project.mdc`, `.github/PULL_REQUEST_TEMPLATE.md`, `docs/AGENT_HANDOFF_PROTOCOL.md`, `docs/agent-ledger.md`, `docs/AYAT_PROJECT_BIBLE.md`.
- Verification: GitHub branch tree and PR metadata inspected; GitHub Actions quality workflow observed queued/in progress for the latest push. Local test commands and Windows microphone/speaker tests: `NOT RUN`.
- Known limits: agents can share committed/pushed work, PR diffs and ledger entries; they cannot automatically see another workstation's uncommitted edits or private runtime state.
- Next action: wait for the latest quality workflow, inspect job results, run local validation if a checkout is available, and keep PR #6 draft until all required checks are green.


### 2026-12-09 — Open-source research, requirements alignment and VXE animation upgrade
- Agent/tool: ChatGPT GitHub coding workflow
- Branch: `fix/ayat-mainline-stabilization-20261209`
- PR: [#6](https://github.com/tarikk786786/ayat/pull/6) (open, draft, not merged)
- Base: `main`; branch head before this ledger append: `c450885544890dbf82700dcb55c4e8af1937a1c9`
- Research: reviewed GitHub candidates across local/streaming voice, WebRTC/barge-in, avatar visemes, GPU VFX, durable agent harnesses, memory/evals and Urdu/Hinglish ASR/TTS. Added a source-linked adoption/rejection map in `docs/AYAT_OPEN_SOURCE_UPGRADE_RESEARCH.md`.
- Runtime changes: added state-driven VXE aura/orbit effects, listening meter, 2D fallback state effects and runtime reduced-motion behavior; hardened visual quality detection for SSR/test environments.
- Voice contract: added supported spoken-language list (Hinglish + Urdu), updated benchmark scope and regression assertions; aligned requirements and voice documentation. Additional-language heuristics are not advertised as AYAT supported modes.
- Changed paths include: `dashboard/web/src/components/AyatCore3D.tsx`, `dashboard/web/src/styles/ayat.css`, `dashboard/web/src/visual/quality.ts`, `core/human_voice/pipeline.py`, `core/human_voice/benchmark.py`, `tools/test_human_voice_intelligence.py`, `docs/AYAT_OPEN_SOURCE_UPGRADE_RESEARCH.md`, `docs/AYAT_HUMAN_VOICE_INTELLIGENCE.md`, `docs/AYAT_REQUIREMENTS_LEDGER.md`, `docs/AYAT_FRONTEND_EFFECTS_REGISTER.md`, `docs/AYAT_VISUAL_EXPERIENCE_ENGINE.md`, `docs/AYAT_CURRENT_FEATURE_MATRIX.md`, `AGENTS.md`, `ANTIGRAVITY_START_HERE.md`, `GEMINI.md`, `CLAUDE.md`.
- Verification: Python compile job passed on earlier code-containing workflow run `e775c7cf4821bb3c16bc146753a83df11d956601`; latest complete frontend build has not yet been observed. Human-voice functional tests, browser visual regression and Windows mic/speaker tests: `NOT RUN`.
- Adoption decisions: no new runtime dependencies installed. High-memory local S2S, WebRTC transport, rig/viseme packages and WebGPU effects remain optional research candidates until measured and tested.
- Known gaps: current jaw animation is still an approximation, no true timed viseme pipeline; full-duplex voice barge-in remains partial; the UI visual graph must be wired to real ORIN/task events.
- Next action: inspect latest CI run, run human-voice regression suite and frontend build, then capture browser screenshots/performance on Windows before making PR ready.


## 2026-12-09 — Voice interruption cancellation boundary

- Audited the conversation panel and found that Stop/mic activation only stopped local playback; pending chat and TTS fetches could still resolve and speak after interruption.
- Added separate AbortControllers for chat and speech synthesis requests. Stop and microphone activation now cancel pending client requests plus local playback; component cleanup aborts pending requests.
- Updated microphone and composer copy to state Hinglish / Urdu interaction scope.
- Added `docs/AYAT_VOICE_BARGE_IN_AUDIT.md` to record behavior and limitations.
- Important limitation: browser AbortController does not prove cancellation of server-side LLM/TTS work. Full-duplex streaming, provider cancellation propagation, and Windows device E2E remain unverified.
- Verification: GitHub Actions run for the code commit was in progress at audit time; re-check the latest run before making a pass claim. Hardware tests remain NOT RUN.


## 2026-12-09 — Enforce spoken-language support at runtime

- Found a mismatch: the user-facing contract says Hinglish and Urdu only, while the legacy router and synthesis ladder could still route Hindi-only / English-only utterances to VEXYL, Sarvam, Azure, Gemini fallback labels, or an arbitrary Windows SAPI female voice.
- Added an explicit supported_spoken_language gate in core/voice_router.py. Unsupported Hindi-only and English-only requests now return UNSUPPORTED_SPOKEN_LANGUAGE and do not select a fallback voice.
- Added the same guard at the start of core/voice_pipeline.synthesize_speech; no unsupported utterance reaches TTS or Windows SAPI.
- Restricted Windows SAPI fallback to an installed female voice whose locale exactly matches the target hi-IN (Hinglish target) or ur-IN (Urdu). Removed the arbitrary any-female-voice fallback.
- Kept explicitly selected VEXYL voices only when the preferred voice matches the detected supported mode; a mismatched preference cannot override language routing.
- Updated ASR prompt, diagnostics, human-voice documentation, and added tools/test_voice_language_contract.py.
- Added the dependency-free contract test to .github/workflows/ayat-quality.yml. The existing full voice integration/browser/hardware tests remain separate and have not been claimed as passing.
- CI for the latest follow-up commit must complete before marking this work verified.


## 2026-12-09 — Keep AYAT API responsive during model and TTS work

- Audited dashboard voice endpoints and found synchronous chat and TTS calls were executed directly inside async FastAPI handlers, potentially blocking the ASGI event loop during provider/network/model work.
- Moved chat_turn and synthesize_speech into asyncio.to_thread calls. This keeps the event loop responsive for new requests and microphone/transcription traffic while those synchronous calls run.
- This is not hard cancellation: aborting the browser request still does not forcibly terminate the worker thread or remote provider operation. That limitation is recorded in AYAT_VOICE_BARGE_IN_AUDIT.md.
- CI for the latest commit must complete; Windows mic/speaker E2E and provider cancellation remain unverified.


## 2026-12-09 — Prevent Hinglish from reaching Hindi-only Azure TTS

- Follow-up inspection found the synthesis ladder could still select Azure hi-IN-SwaraNeural for a Hinglish utterance whenever Azure credentials were configured, even though the router correctly marked Azure as Urdu-only for this product contract.
- Restricted this Azure fallback branch to Indian Urdu only. Hinglish now uses its supported VEXYL/Sarvam path, a locale-matched hi-IN Windows voice if installed, or a truthful no-engine result; it is no longer sent to the Hindi-only Azure voice.
- CI for the final branch head must complete before claiming verification.

## 2026-12-09 — Guard stale voice turns and transcription races

- Audited the existing browser flow: MediaRecorder captures one utterance, server-side ASR returns a transcript, /api/chat produces a reply, and /api/voice/synthesize returns audio for browser playback. This is not continuous streaming/full-duplex voice.
- Added a monotonic turn-generation guard in ConversationPanel. A Stop action or new mic session invalidates all pending continuations; stale chat/transcription/TTS results cannot start playback or overwrite the newer UI state.
- Added an AbortController for the transcription request, aborted it on Stop, component unmount, and when a new typed turn supersedes it.
- Added stale getUserMedia result cleanup, active-recording stop on interrupt, and generation-guarded delayed state resets/audio-ended callbacks.
- Changes are on fix/ayat-mainline-stabilization-20261209; PR #6 remains open/draft and main remains unchanged.
- Verification: the new head triggers GitHub Actions run #100; it was queued when checked. No Windows mic/speaker E2E or real provider hard-cancellation test was run. Do not claim those are verified.
- Remaining work: inspect final CI result, add browser-level race tests if the existing frontend test harness supports them, then design cooperative server/provider cancellation and true streaming separately.


## 2026-12-09 — Propagate cooperative chat cancellation

- Added authenticated /api/chat/cancel with a per-turn threading.Event registry; turn IDs are validated and registry entries are removed in a finally block.
- Passed cancellation state into chat_turn and the provider fallback path. Work checks cancellation before processing, between provider attempts, after provider responses, and before assistant persistence.
- ConversationPanel now sends the backend cancel signal on Stop/mic takeover/unmount, while still aborting its browser request and invalidating stale continuations.
- Added tools/test_conversation_cancellation.py and included it in the Python quality workflow.
- Limitation: blocking provider calls already in flight are not forcibly interrupted; cancellation is cooperative at safe boundaries. True streaming and device/browser E2E are not implemented/verified.


- Follow-up hardening: cooperative cancellation now also stops an active MediaRecorder, releases microphone tracks, closes the capture AudioContext, cancels the VAD animation loop, and suppresses stale microphone permission/setup errors. This closes a capture-resource leak during interrupt/restart.


## 2026-12-09 — Complete AYAT × Mark-LVIII M0–M14 Unification

- Agent/tool: Antigravity
- Branch: `integration/ayat-mark-lviii-jarvis` (branched from `cursor/phase-zero-to-e-sync` at `d27cfd6`)
- Source commits integrated/recovered: `tarikk786786/ayat` (`pr/6`, `cursor/reference-integration-map-007b`, `cursor/activepieces-integrations-gateway-705a`, `feat/agentic-os-frontend-skill`, `pr/5`, `pr/2`, `pr/1`, `ayat/main`) unified on `Mark-LVIII`.
- Summary of milestones completed (`M0`–`M14`):
  - **M0–M1**: Recovered all multi-agent rules, architecture specs, inventories, and integration maps (`docs/AYAT_MARK_VIII_MASTER_ARCHITECTURE.md`, `docs/AYAT_RECOVERED_WORK_INVENTORY.md`, `docs/UNIFIED_FEATURE_MATRIX.md`, `docs/UNIFIED_MODULE_MAP.md`, `docs/AYAT_INTEGRATION_MAPPING.md`).
  - **M2 (`c455ec8`)**: Migration 9, Part L `core/event_bus.py` with secret redaction & connection cleanup, SQLite-persisted `core/permission_broker.py`, `core/ayat_store.py` payload validation.
  - **M3 (`2cdbb21`)**: Unified 8-brain / 20-provider routing (`lmstudio`, `llamacpp`, `vllm`, `qwen`, Claude), `EXTENDED_TASK_ROUTING`, `local_first`/`offline_only`, context budget trimming, usage tracking, and cooperative `/api/chat/cancel`.
  - **M4 (`25d7be1`)**: Enforced Hinglish + Urdu spoken-language contract (`core/voice_router.py`, `core/voice_pipeline.py`), strict `hi-IN`/`ur-IN` SAPI female locale check, Edge/OpenAI TTS adapters, and turn-generation + AbortController barge-in cancellation.
  - **M5 (`d0aafee`)**: Integrated VXE reactive stage, `AyatCore3D.tsx`, `ModestCompanionPortrait.tsx`, `SupportOrb.tsx`, zero-dep `MotionShell.tsx`, desktop `gui/companion_portrait.py` + `support_orb.py`, and `core/emotion_engine.py`.
  - **M6 (`c312acb`)**: Migration 10 + 9-layer `core/memory_facade.py` with TF-IDF semantic retrieval, conflict/duplicate checks, Fernet encryption, export, and purge.
  - **M7 (`4ba8615`)**: Recovered `core/plugin_catalog.py`, `plugins/companion_checkin.py`, `plugins/jarvis_status.py`, `agent_presence_board()`, `/api/plugins*`, and fixed `FastMCPDeprecationWarning`.
  - **M8 (`ee6dc79`)**: Wired `permission_broker` + `event_bus` auditing across `actions/computer_control.py`, `actions/window_control.py`, `actions/browser_control.py`, `core/desktop_services.py`, and `core/desktop_browser.py`.
  - **M9 (`b121aac`)**: Recovered `core/integrations/*`, Activepieces/Composio/Nango/OpenConnector registry, `deploy/`, `IntegrationsPanel.tsx`, `plugins/activepieces_gateway.py`, and 9 `/api/integrations*` routes.
  - **M10–M11 (`89dd092`)**: Added AST dependency/orphan/broken-import scanner + 3-mode self-improvement gate (`core/self_engineering.py`), weekly research digest (`core/evolve/reporting.py`), and API endpoints.
  - **M12 (`4170d92`)**: Unified PyQt6 HUD (`CommandCenterPage`, `OrganisationOfficePage`, `PluginsPage`, `WebOSPage`, 13 `gui/ops_pages.py` pages), Web OS (`CommandCenter`, `OrganisationOffice`, `OperationalPanels`, `SupportOrb`, `/api/desktop/status`, `/api/dev/session`, `/api/research*`), fixed React object child crash in `OsWorkspaces.tsx`, and recovered `packaging/` + `.github/workflows/windows-exe.yml`.
  - **M13–M14**: Completed `docs/TEST_AND_VERIFICATION_MATRIX.md`, `docs/MIGRATION_AND_ROLLBACK.md`, `docs/CHANGELOG.md`, and final verification sweeps.
- Verification observed on this Windows 11 host:
  - `compileall` (0 errors), `npm --prefix dashboard/web run build` (2191 modules, 0 TS errors), `verify_push_ready.py` (`READY: verified for push`), `test_ayat_suite.py` (18/18), `test_desktop_startup.py` (offscreen PyQt6 startup, 33 stack pages), `test_self_engineering_and_research.py` (AST broken/optional import scan, 0 high security findings, perf snapshot, weekly report write), and all recovered/new Playwright & integration verification suites (`0 console/page errors`).
  - Honest gaps recorded: `test_window_control.py` failed 3/21 checks (background foreground lock + single-monitor virtual bounds); host lacks `hi-IN`/`ur-IN` SAPI voice packs / VEXYL / Edge TTS so Hinglish TTS returns `NO_TTS_ENGINE`; PyInstaller Windows EXE smoke build (`packaging/build_windows.ps1`) was checked statically via `test_packaging_spec.py` but not built/launched interactively.
- Next action: Optionally push `integration/ayat-mark-lviii-jarvis` to an authorized personal remote and run `.github/workflows/windows-exe.yml` + interactive hardware mic/speaker QA.


## 2026-12-09 — Prompt 3 Deep Runtime Unification, Self-Healing & Project Index

- Agent/tool: Antigravity
- Branch: `integration/ayat-mark-lviii-jarvis`
- Changes:
  - Fixed missing `GET /api/islamic` endpoint in `dashboard/server.py` (backed by `core/islamic_knowledge.py`) so all 91 frontend API paths match registered backend routes (`0` missing).
  - Connected `core/event_bus.subscribe()` to `DashboardServer` `/ws` WebSocket push and added `GET /api/events/stream` SSE + unified `GET /api/logs` merging `event_bus` and `desktop_services` events; wired authenticated WebSocket listener into `dashboard/web/src/App.tsx` and rebuilt `dashboard/static/os/`.
  - Added `core/project_index.py` (incremental `(mtime_ns, size)` persistent index under `memory/project_index.json`), added `diagnose_and_heal()`, `audit_unused_imports()`, `security_audit()`, `runtime_performance_snapshot()`, and `run_self_diagnostics()` to `core/self_engineering.py`, and exposed `/api/intelligence/security-audit`, `/api/intelligence/performance`, `/api/intelligence/diagnostics`, `/api/intelligence/project-index`, and `/api/intelligence/self-heal`.
  - Added `tools/test_desktop_startup.py` and `tools/test_runtime_unification.py`, and expanded `.github/workflows/ayat-quality.yml`.
- Verification: `compileall`, `npm --prefix dashboard/web run build`, `verify_push_ready.py`, `test_runtime_unification.py`, `test_desktop_startup.py`, `test_self_engineering_and_research.py`, `test_web_3d_os.py`, and `test_ayat_complete_os.py` all passed with exit code 0.


## 2026-12-09 — Prompt 4 Autonomous Workflows, Proactive Engine & Sandbox Self-Improvement

- Agent/tool: Antigravity
- Branch: `integration/ayat-mark-lviii-jarvis`
- Changes:
  - Added Migration 11 (`autonomous_workflows`) in `core/migrations.py` and `core/autonomous_runtime.py` (checkpoint save, dependency check, pause/resume/cancel across restarts, CPU/RAM/cost `resource_guard()`).
  - Added `core/proactive.py` (configurable quiet-hours & pause-aware notifications evaluating real paused/failed tasks and research discoveries).
  - Added `stage_sandbox_patch_workflow()` in `core/self_engineering.py` and `MODEL_CAPABILITY_PROFILES` + `select_resilient_provider()` in `core/brain_orchestrator.py`.
  - Exposed `/api/autonomy/*` and `/api/proactive/*` in `core/ayat_intelligence.py`, wired workflow controls in `OsWorkspaces.tsx` (`AgentsTasksPanel`), and added `tools/test_prompt4_workflows.py` covering Workflows A–F.
- Verification: `tools/test_prompt4_workflows.py` (Workflows A–F), `tools/test_brain_and_factory.py` (4/4), `tools/test_runtime_unification.py` (all 92 FE routes matched), and `tools/verify_push_ready.py` passed after commit.


## 2026-12-09 — Prompt 5 Production-Ready System, Portable Core, Backups & 24/7 Reliability

- Agent/tool: Antigravity
- Branch: `integration/ayat-mark-lviii-jarvis`
- Changes:
  - Added `core/production_ops.py` (performance profiles `low_resource`/`balanced`/`high_performance`, `SingleInstanceGuard`, `rotate_logs()`, bounded-backoff `ServiceWatchdog`, `build_diagnostic_bundle()`), `core/hardware_hal.py` (honest HAL slots), and `core/updater.py` (controlled version/migration check + pre-update backup/rollback metadata).
  - Upgraded `core/ayat_store.py` (`validate_backup()`, `restore_backup()` with `.pre_restore.bak` rollback, `prune_backups()`), exposed authenticated `/api/ops/*` routes in `core/ayat_intelligence.py`, added `scripts/setup_windows.ps1` and `.github/workflows/ayat-release.yml`, and updated `.github/workflows/ayat-quality.yml`.
  - Created/updated Prompt 5 docs (`INSTALLATION.md`, `WINDOWS_SETUP.md`, `DEPLOYMENT.md`, `PORTABLE_ARCHITECTURE.md`, `DATABASE_BACKUP.md`, `UPDATE_AND_ROLLBACK.md`, `OPERATIONS.md`, `TROUBLESHOOTING.md`, `RELEASE_PROCESS.md`) and `tools/test_prompt5_production.py`.
- Verification: `tools/test_prompt5_production.py`, `tools/test_prompt4_workflows.py`, `tools/test_runtime_unification.py`, `tools/test_desktop_startup.py`, `tools/test_self_engineering_and_research.py`, and `tools/verify_push_ready.py` all passed cleanly after the final commit.


## 2026-12-14 — Master Unification Phase 0–1: audit, Qt-primary decision, API contracts

- Agent/tool: Claude Code (Sonnet 5)
- Branch: `feat/ayat-master-unification-20261214` (base `86d1f6a` on `integration/ayat-mark-lviii-jarvis`; Phase 0 commits `5239748`, `692affa`)
- Goal: Unify old AYAT (`tarikk786786/ayat`), new AYAT-by-Google, and Mark-LVIII into the destination repo per master directive; establish evidence baseline before code changes.
- Summary:
  - Phase 0 audits (3 parallel read-only agents): Mark-LVIII has 3 brain stacks + 3 frontends; old AYAT unique value = ONNX Silero barge-in with 96.2% synthetic FP (port improved, default OFF, ADR-005); AYAT-by-google holds original 92 phases in `phases92.ts`, broke Hinglish/Urdu contract, unlicensed.
  - Fixed baseline gate FAIL: cp1252 `UnicodeEncodeError` from emoji prints (145 sites/17 files). Added `core/paths.py:configure_console()` (utf-8/replace), wired into `ayat_launcher.py` + `memory/memory_manager.py`. Suite 18/18 PASS under default cp1252.
  - Docs added: `docs/AYAT_CURRENT_STATE_AUDIT.md`, `AYAT_CAPABILITY_INVENTORY.md`, `AYAT_MERGE_MATRIX.md`, `AYAT_ARCHITECTURE_DECISIONS.md` (ADR-001..011), `AYAT_TECHNOLOGY_RESEARCH.md`, `AYAT_TOOL_SELECTION.md`, `AYAT_LICENSE_AUDIT.md`, `AYAT_RESOURCE_BENCHMARK_PLAN.md`, `AYAT_92_CAPABILITY_ROADMAP.md` (92/92 recovered, none DONE without evidence), `AYAT_EXECUTION_STATE.md`, `AYAT_API_CONTRACTS.md` (Phase 1: single `chat_turn` entry, modes behind it, routing/tool/memory/event/voice contracts grounded in existing signatures).
  - ADR-004 DECIDED by user 2026-12-14: **Qt primary** shell, `/os/` secondary, command-center stub dropped. Packaging alignment still pending (EXE currently dashboard-only).
  - Doc honesty fixes: `CAPABILITY_MATRIX.md` barge-in row → cooperative-cancel implemented / full-duplex partial; memory row → TF-IDF truth. `REQUIREMENTS_LEDGER.md` R6 clarified (layers = hit sources, not embeddings).
- Changed paths: `core/paths.py`, `memory/memory_manager.py`, `ayat_launcher.py`, `CAPABILITY_MATRIX.md`, `REQUIREMENTS_LEDGER.md`, `docs/AYAT_*.md` (11 new), `docs/agent-ledger.md`.
- Tests: `tools/verify_push_ready.py` PASS/READY @ `5239748` (secret scan, compileall, suite 18/18, vite build); `tools/test_desktop_startup.py` PASS (RSS 109.56 MB). Live mic/voice E2E: NOT RUN. Full gate re-run for this entry: see commit following this ledger update.
- Known gaps / blockers: license (CC BY-NC 4.0 vs unlicensed AYAT-by-google — no cross-repo code copying); canonical-remote conflict (AGENTS.md says `tarikk786786/ayat` canonical, directive says Mark-LVIII destination — confirm before push); EXE Qt-packaging alignment; quiet-machine resource baseline pending.
- Next action: Phase 2 brain-collapse step 1 (no behavior change) + Phase 4 Silero ONNX port prep per ADR-005; confirm push target with user.


## 2026-12-14 — PR #7 conflict resolution: merge ayat/main into feat/ayat-master-unification-20261214

- Agent/tool: Claude Code (Sonnet 5)
- Branch: `feat/ayat-master-unification-20261214`; PR: https://github.com/tarikk786786/ayat/pull/7
- Base: `3c52bfa`; ours `54dcf8d` (Mark-LVIII lineage), theirs `ayat/main` `5e48146` (52 commits).
- Resolution policy (docs/AYAT_MERGE_MATRIX.md): ours where Mark ahead (38 files incl. brain_orchestrator 560L vs 232L, memory_facade 618L vs 224L, dashboard/server.py 3553L vs 2474L, requirements keeps fastmcp/defusedxml/mcp<3); theirs-only additions kept (providers/vad_silero.py, tools/test_barge_in_performance.py, gui barge-in panel, memory/config_manager barge-in cfg, readme/architecture updates).
- Barge-in transplant into our main.py per ADR-005 (their inline duplicate removed; single owner = providers/vad_silero.SileroVAD + new sync process_pcm/reset_state): median smoothing n=6, threshold 0.65, min_frames 5, EchoGuard dual-gate, VAD reset on TTS start + after interrupt, **default OFF** (recorded-audio FP validation still pending).
- Junk dropped per merge matrix: 4/5 benchmark JSONs (latest → reports/), memory/tasks/t12*.json dumps (+ gitignore), stale dashboard assets, skills/.history.
- Tests on merged tree: tools/verify_push_ready.py PASS/READY (suite 18/18, vite build); tools/test_desktop_startup.py PASS (RSS 110.16 MB); test_voice_pipeline 20/20 PASS; test_voice_always_listening 5/5 PASS (real HW mic/speakers detected, honest-no-hi-IN-sapi); test_voice_language_contract 3/3 OK; tools/test_barge_in_performance.py reports NOT PRODUCTION READY (synthetic FP > 5%) — expected, barge-in remains OFF. Live barge-in mic E2E: NOT RUN.

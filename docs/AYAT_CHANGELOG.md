# AYAT Changelog

## Unreleased — Phase Zero + Phase C (2026-12-09, Asia/Calcutta)

### Added (Phase Zero)
- Full architecture/audit doc set under `docs/AYAT_*.md`
- `docs/audit-baseline/` evidence (suite logs, SHA)
- Hermes / InfiniBot adaptation blueprints + runtime audit plan (from repair branch)

### Changed (Phase C — core unification)
- `brain_orchestrator`: keyless local Ollama/LM Studio in provider chain; `OLLAMA_BASE_URL` / `OLLAMA_MODEL`
- `conversation_engine`: honor local-only mode, saved local model, active provider preference
- `orin_control_plane`: classify action+title; fail-closed unknown actions; `approve_task`, runtime link + status sync; collision-resistant IDs
- `dashboard/server.py`: ORIN→TaskEngine dispatch; ignore client `approved` on create; fail-closed smart-home/terminal/capability routes; live task status sync
- Branding: README + setup identity → AYAT (upstream attribution retained)
- Tests: `test_local_provider_chain`, `test_orin_approval_and_runtime_link` — suite now **8/8 PASS** in this environment

### Follow-up after deep audits
- Capability Center no longer hardcodes `approved: true`
- Auto-login copy → AYAT
- Chat records orchestrator route suggestions on the event bus
- `docs/AYAT_AUDIT_FOLLOWUPS.md` captures agent findings vs Phase C status

### Still open
- Automations still mark success without executing `action_json`
- MCP remains registry-only (no protocol client)
- Web mic still browser `SpeechRecognition` en-IN on this branch (PR #2 not yet adapted)
- Specialist-to-profile routing still maps to `general`
- `validate_tool_permission` still unused on Live tool path
- LiteLLM / LangGraph / vector memory not introduced (by design)

### Visual Experience Engine V1
- Curated GitHub effects catalogue → `docs/AYAT_FRONTEND_EFFECTS_REGISTER.md`
- Architecture → `docs/AYAT_VISUAL_EXPERIENCE_ENGINE.md`
- `dashboard/web/src/visual/*`: tokens, quality tiers, Zustand store, custom ParticleOrb
- Core mode uses state-driven particle sphere (no tsParticles/Vanta install)
- ECO/BALANCED/HIGH particle budgets; brand motion CSS tokens
- Web build verified (`npm run build`)

### E2E integration audit pass
- Real automation executor (`notify` / `obsidian` / `orin_task`); unsupported fails honestly
- MCP status honesty (REGISTERED/INTERNAL; no fake ACTIVE/CONNECTED)
- Skill smoke test reports dependency/doc checks without claiming tool execution
- Multilingual dashboard mic via MediaRecorder + cached Whisper (`faster-whisper` dep)
- Settings UI wired to `/api/settings` (local-only)
- Removed unused LivingCoreMesh; documented orphan `llm_client`
- Report: `docs/AYAT_E2E_INTEGRATION_AUDIT.md`
- Suite now **9/9** including honesty tests (when run via `test_ayat_suite.py`)

### Next
- Real MCP SDK client
- Broader automation action types
- VXE V2: Motion + XYFlow + ECharts (selective)
- Windows Live + Playwright E2E verification

## Prior
- `3c52bfa` — feat(ayat): complete AYAT OS backend, voice pipeline, 3D avatar & web workspace

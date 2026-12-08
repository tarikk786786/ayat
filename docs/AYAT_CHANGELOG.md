# AYAT Changelog

## Unreleased — Phase Zero audit (2026-12-09, Asia/Calcutta)

### Added
- `docs/AYAT_REPOSITORY_AUDIT.md` — evidence-based repository audit
- `docs/AYAT_CURRENT_FEATURE_MATRIX.md` — feature status inventory
- `docs/AYAT_GAP_ANALYSIS.md`
- `docs/AYAT_MASTER_ARCHITECTURE.md`
- `docs/AYAT_AGENT_ARCHITECTURE.md`
- `docs/AYAT_MODEL_ROUTING.md`
- `docs/AYAT_MEMORY_ARCHITECTURE.md`
- `docs/AYAT_CAPABILITY_SYSTEM.md`
- `docs/AYAT_MCP_ARCHITECTURE.md`
- `docs/AYAT_SECURITY_MODEL.md`
- `docs/AYAT_EVENT_ARCHITECTURE.md`
- `docs/AYAT_IMPLEMENTATION_ROADMAP.md`
- `docs/AYAT_TESTING_STRATEGY.md`
- `docs/AYAT_DEPENDENCY_REGISTER.md`
- `docs/audit-baseline/` — SHA, suite logs, import checks

### Known limitations (baseline `main` @ 3c52bfa)
- ORIN tasks / approvals do not dispatch TaskEngine
- Automations mark success without executing actions
- MCP registry has no protocol client
- Client `approved` flags trusted on several routes
- Local Ollama omitted from provider chain without API key
- Web mic uses browser SpeechRecognition `en-IN`
- README still branded Mark LVIII

### Next
- Phase C core unification (adapt PR #1 patterns)
- Phase F voice mic path (adapt PR #2 patterns)

## Prior
- `3c52bfa` — feat(ayat): complete AYAT OS backend, voice pipeline, 3D avatar & web workspace

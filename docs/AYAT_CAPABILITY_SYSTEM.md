# AYAT — Capability System

## Current (Phase D)

- Discovery: `capability_discovery.py` (GitHub/HF/PyPI/npm heuristics)
- Adapt: `capability_adapter.py` / factory writes `skills/*.json` + SKILL.md
- Registry: `skill_registry.py` lists manifests
- Test runner: `smoke_test_skill()` invokes allowlisted probes (`core/skill_smoke.py`)
- Lifecycle: `core/capability_lifecycle.py` persists evidence-backed states in SQLite
- Fixture: `skills/ayat_echo_smoke` → `SMOKE_PASSED` + `HEALTH_CHECKED`
- Skills without a smoke probe return `NO_RUNTIME` (loadable ≠ tested)

Creating a manifest ≠ installing a runtime. Registering ≠ connecting. READY deps ≠ smoke passed.

## Lifecycle

```
DISCOVERED → VERIFIED → ANALYZED → APPROVAL_REQUIRED
  → INSTALLING → INSTALLED → HEALTH_CHECKED → ENABLED
(+ DISABLED | FAILED | UPDATE_AVAILABLE | ROLLBACK | UNINSTALLED)
```

Each transition requires evidence (checksum, license check, install exit code, health probe).
`HEALTH_CHECKED` requires `evidence.smoke_ok=true` from a real smoke invoke.
Local on-disk skills may start at `INSTALLED` so `/api/skills/{slug}/test` can advance them.

APIs: `GET /api/capabilities/lifecycle`, `POST /api/capabilities/{slug}/transition`.

## Components

| Component | Role | Status |
|---|---|---|
| Registry | Canonical capability records | Partial (`capability_lifecycle` table) |
| Loader | Import/entry resolution | Smoke allowlist only |
| Version manager | History under `skills/.history` | Exists |
| Dependency manager | Declare + verify imports | Manifest deps check |
| Installer | Optional packages with approval | Not yet |
| Runtime adapter | Call into actions/MCP/HTTP | MCP stdio + skill smoke |
| Health checker | On-demand smoke | Phase D |
| Permission manager | ORIN risk levels | Exists |
| Rollback manager | Restore prior manifest | Exists partially |
| Test runner | Real smoke invoke | Phase D |

## Sources

GitHub, MCP registries, Vercel Skills, package indexes, approved marketplaces — with authenticity/license/security review before install.

## Candidates

Official MCP SDK + Vercel Skills docs as references. Do not auto-install arbitrary repos.

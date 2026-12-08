# AYAT — Capability System

## Current

- Discovery: `capability_discovery.py` (GitHub/HF/PyPI/npm heuristics)
- Adapt: `capability_adapter.py` / factory writes `skills/*.json` + SKILL.md
- Registry: `skill_registry.py` lists manifests
- Dashboard Capability Center can post `approved: true` from the browser
- “Test skill” endpoint checks `status == READY` only

Creating a manifest ≠ installing a runtime. Registering ≠ connecting.

## Target lifecycle

```
DISCOVERED → VERIFIED → ANALYZED → APPROVAL_REQUIRED
  → INSTALLING → INSTALLED → HEALTH_CHECKED → ENABLED
(+ DISABLED | FAILED | UPDATE_AVAILABLE | ROLLBACK | UNINSTALLED)
```

Each transition requires evidence (checksum, license check, install exit code, health probe).

## Components to build/upgrade

| Component | Role |
|---|---|
| Registry | Canonical capability records |
| Loader | Import/entry resolution |
| Version manager | History under `skills/.history` (exists) |
| Dependency manager | Declare + verify imports |
| Installer | Optional packages with approval |
| Runtime adapter | Call into actions/MCP/HTTP |
| Health checker | Periodic/on-demand |
| Permission manager | ORIN risk levels |
| Rollback manager | Restore prior manifest (exists partially) |
| Test runner | Real smoke invoke |

## Sources

GitHub, MCP registries, Vercel Skills, package indexes, approved marketplaces — with authenticity/license/security review before install.

## Candidates

Official MCP SDK + Vercel Skills docs as references. Do not auto-install arbitrary repos.

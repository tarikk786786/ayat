# Migration & Rollback Guide (M0–M14)

## Branch Strategy & Provenance

- **Original Host Branch (`FatihMakes/Mark-LVIII`)**: Preserved untouched (`origin/main`). Never push or force-push to upstream `FatihMakes/Mark-LVIII`.
- **Source AYAT Branch (`tarikk786786/ayat`)**: Preserved untouched across all fetched branches (`ayat/main`, `ayat/pr/1`..`ayat/pr/6`, `ayat/cursor/reference-integration-map-007b`, `ayat/cursor/activepieces-integrations-gateway-705a`).
- **Unified Integration Branch**: `integration/ayat-mark-lviii-jarvis` (created from `cursor/phase-zero-to-e-sync` at `d27cfd6`).
- **License & Attribution**: Root `LICENSE` (`CC BY-NC 4.0`, original `Mark-LVIII` attribution by FatihMakes) and AYAT attribution (Created by Tarik Islam) remain intact.

## Database & Configuration Migration

- **Schema Migrations (`core/migrations.py`)**:
  - Migrations `9` (`unified_events`, `permission_grants`, `permission_audit_logs`) and `10` (`semantic_memories`) run automatically on startup cleanly via `CREATE TABLE IF NOT EXISTS`.
  - No destructive schema drops or rewrites are performed against existing SQLite tables in `memory/ayat_os.db`.
- **Configuration & Secrets**:
  - `config/api_keys.json` remains user-local; integration credentials and sensitive memories use `core/secretstore.py` / Fernet encryption.

## Rollback Procedure

1. **Per-Milestone Git Revert**: Each milestone (`M0`–`M14`) sits in an atomic commit on `integration/ayat-mark-lviii-jarvis`:
   - Inspect commits: `git log --oneline -15`
   - Revert any single milestone cleanly without force-pushing: `git revert <commit_sha>`
2. **Full Branch Rollback**: Return to pre-integration baseline (`cursor/phase-zero-to-e-sync` at `d27cfd6`) via:
   - `git checkout cursor/phase-zero-to-e-sync`
3. **Web OS Static Bundle Rebuild**: If reverting frontend commits (`M4`, `M5`, `M12`), rebuild `dashboard/static/os/` with:
   - `npm --prefix dashboard/web run build`
4. **Pre-Push Verification Gate**: Always run before pushing to an authorized fork/origin:
   - `.venv\Scripts\python.exe tools\verify_push_ready.py`

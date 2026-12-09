# UPDATE & ROLLBACK — AYAT × Mark-LVIII

Implemented in [core/updater.py](core/updater.py) and [docs/MIGRATION_AND_ROLLBACK.md](docs/MIGRATION_AND_ROLLBACK.md).

## Controlled Update Workflow
1. **Check Status (`GET /api/ops/update-check` / `check_for_updates()`)**:
   - Inspects active branch/commit, dirty local tree status (`blockers` flagged if uncommitted edits exist), pending commits against authorized fork/branch (`ayat` remote), and SQLite migration schema version.
2. **Pre-Update Verified Backup (`prepare_update_backup()`)**:
   - Runs `create_backup()` + `validate_backup()`, recording `rollback_commit` and `git revert` / `git checkout` commands without touching secrets or overwriting `config/api_keys.json`.
3. **Apply & Verify**:
   - Never force-pushes or pushes to upstream `FatihMakes/Mark-LVIII`.
   - Rebuild Web OS (`npm --prefix dashboard/web run build`), run `.\.venv\Scripts\python.exe tools\verify_push_ready.py`, and restart cleanly.

## Rollback
- **Application Code**: `git checkout <prior_sha>` or `git revert <commit_sha>` + `npm --prefix dashboard/web run build`.
- **Database State**: `POST /api/ops/backup/restore` with pre-update backup filename (`ayat_os_*.db`) or restore `.pre_restore.bak`.

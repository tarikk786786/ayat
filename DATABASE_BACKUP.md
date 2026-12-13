# DATABASE & BACKUP RELIABILITY — AYAT × Mark-LVIII

## Persistent Stores (`data_dir()/memory/`)
- `ayat_os.db`: Conversations, messages, user memory, `semantic_memories` (v10), `unified_events` (v9), `permission_grants`, `permission_audit_logs`, `orin_tasks`, `autonomous_workflows` (v11), MCP servers, automations, skills, notifications, `evolve_candidates`, `evolve_runs`.
- `ayat_logs.db`: Legacy desktop terminal/news/device pairing ledger (`list_devices`, `register_device`, `revoke_device`).
- `project_index.json`: Incremental codebase & schema index (`core/project_index.py`).

## Verified Backup & Restore (`core/ayat_store.py`)
- **Backup (`create_backup()` / `POST /api/backup`)**: Copies `ayat_os.db` cleanly, runs `validate_backup()` (`PRAGMA integrity_check` + table check + SHA-256 digest). Never stores plaintext `.env` or `config/api_keys.json` keys inside database backups.
- **Restore (`restore_backup()` / `POST /api/ops/backup/restore`)**: Validates backup file integrity BEFORE overwriting DB, saves `.pre_restore.bak` automatic rollback copy, restores atomically, runs `run_migrations()`, and rolls back automatically if post-restore validation fails.
- **Retention (`prune_backups(keep=10)`)**: Retains recent `N` validated `ayat_os_*.db` snapshots cleanly.

# Memory and Knowledge Engine (`core/memory_facade.py` & `memory/memory_manager.py`)

## 1. Unified 9-Layer Memory Architecture
All desktop, web, mobile, and voice clients share one authorized memory engine via `core.memory_facade`:
1. **Working / Short-term** (`short_term`, `working`): bounded TTL buffer (`_SHORT_TERM`).
2. **Episodic Conversation** (`episodic`): `memory/ayat_os.db` (`conversations`, `messages`).
3. **Long-Term Approved Personal** (`personal`): `memory/long_term.json` (requires `approved=True`).
4. **Semantic Vector Index** (`semantic`): SQLite `semantic_memories` with cosine similarity scoring and optional Fernet encryption for `sensitivity="sensitive"`.
5. **Project Memory** (`project`): `long_term.json/projects` + indexed semantic recall.
6. **Task Memory** (`task`): ORIN `tasks` + `memory/tasks/*.json`.
7. **Tool & Action History** (`tool_history`): `unified_events` audit stream.
8. **Knowledge & Research Library** (`knowledge`): local Obsidian-compatible vault (`data/obsidian_vault/*.md`).
9. **Preferences & Personalization** (`preferences`): `long_term.json/preferences`.

## 2. Integrity, Privacy & Retention Controls
- **Conflict Detection:** Writing a different value to an existing key returns `CONFLICT_DETECTED` unless `overwrite=True` or `correct()` is called with `approved=True`.
- **Duplicate Detection:** Writing identical normalized text under another key in the same category returns `DUPLICATE_DETECTED`.
- **Encryption:** `sensitivity="sensitive"` encrypts text via `cryptography.fernet.Fernet` before SQLite storage.
- **Export & Retention:** `export_memory_bundle()` and `purge_expired()` support backup and TTL expiry cleanup.

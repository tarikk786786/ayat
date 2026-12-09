# AYAT — Memory Architecture

## Audit of what exists

| Store | Path | Contents | Used by |
|---|---|---|---|
| Long-term JSON | `memory/long_term.json` | identity, preferences, projects, relationships, wishes, notes | desktop tools, prompt core |
| Conversations SQLite | `memory/ayat_os.db` tables `conversations`/`messages` | chat history | web chat |
| System events | migrations/`system_events` | topic bus | event_bus |
| ORIN tasks/audit | same DB | task rows | ORIN |
| Obsidian vault | `data/obsidian_vault/*.md` | notes | sync API |
| TaskEngine files | `memory/tasks/`, `reports/` | background jobs | desktop tasks |

There is **no** single retrieval API with relevance scoring, confidence, and provenance across domains.

## Target domains

1. Working — active conversation + execution context  
2. Episodic — past interactions/outcomes  
3. Personal — user-approved preferences  
4. Project — repos/decisions  
5. Semantic — facts/relations (optional engine)  
6. Procedural — skills/workflows  

## Primary architecture choice

**SQLite + JSON + Markdown vault** remains the source of truth for the CPU-only baseline.

External engines evaluated (Mem0, Letta, Graphiti, Cognee, WikiBrain, Qdrant): **none installed in Phase C**. Re-evaluate one add-on only after measuring retrieval failures on real user data. Avoid multiple competing memories.

## Requirements for the unified API

`memory.retrieve(query, domains, limit) → [{id, domain, text, score, confidence, source, ts}]`  
`memory.write(...)` with approval policy for personal data  
`memory.correct` / `memory.delete` / retention controls  
Duplicate detection and project separation  

## Migration

- Wrap `memory_manager` + `ayat_store` messages behind façade  
- Add provenance fields without breaking existing JSON shape  
- Keep prompt budget (`PROMPT_CORE_CHARS`) behavior  

## Phase E façade (current)

`core/memory_facade.py` exposes:

- `retrieve(query, domains, limit)` → scored hits with `source` + `confidence`
- `write` / `correct` / `delete` for personal long-term entries (**approval required**)
- Domains wired: `personal`, `project` (from `long_term.json`), `episodic` (chat messages)
- `working` reserved for live session callers
- No vector DB / Mem0 / Qdrant installed

APIs: `GET /api/memory/retrieve`, façade status on `GET /api/memory`, shared prompt block via `GET /api/context/shared`.

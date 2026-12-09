# Continuous Research & Open-Source Intelligence (Part J)

## Architecture

AYAT's continuous open-source discovery and evaluation pipeline lives in `core/evolve/`:

- `core/evolve/discovery.py`: Queries public APIs across GitHub, Hugging Face, PyPI, npm, Hacker News (Algolia), arXiv, and local skills/actions (`DEFAULT_QUERIES` covering voice/VAD, Hinglish/Urdu ASR/TTS, MCP servers, local LLM memory, emotion recognition, 3D/R3F avatars, and security sandboxes).
- `core/evolve/scoring.py`: Evaluates candidates with weighted scores (`score_discovery()`), duplicate/overlap detection against `core/evolve/capability_map.py`, and license hard-fail checks (rejecting incompatible or anti-companion licenses).
- `core/evolve/pipeline.py` & `store.py`: Persists `evolve_candidates` and `evolve_runs` in SQLite (`memory/ayat_os.db`) and tracks human decisions (`decide_candidate`).
- `core/evolve/reporting.py`: `generate_weekly_research_report()` builds Markdown + JSON research digests with source URLs, license status, free vs. paid notes, hardware requirements, overlap detection, and recommended adoption phase (`suggest_sandbox_eval`, `watch_and_defer`, `reject_license_or_risk`), exposed via `GET /api/evolve/report`.

## Safety Policy

- **Auto-install is disabled**: Discovered external repositories and packages are never automatically installed or executed.
- Unavailable or rate-limited external sources report honest `ok=False` errors rather than fabricated discoveries.

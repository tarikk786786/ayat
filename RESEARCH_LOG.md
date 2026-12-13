# RESEARCH LOG — AYAT × Mark-LVIII

Canonical open-source intelligence and continuous discovery index.
Detailed evaluations: [docs/AYAT_OPEN_SOURCE_UPGRADE_RESEARCH.md](docs/AYAT_OPEN_SOURCE_UPGRADE_RESEARCH.md) and [docs/CONTINUOUS_RESEARCH_SYSTEM.md](docs/CONTINUOUS_RESEARCH_SYSTEM.md).

## Continuous Research Pipeline (`core/evolve/`)

- **Sources (`core/evolve/discovery.py`)**: GitHub, Hugging Face, PyPI, npm, Hacker News Algolia API, arXiv public Atom feed, and local skills/actions across `DEFAULT_QUERIES`.
- **Evaluation (`core/evolve/scoring.py`)**: Scores candidates on AYAT fit, duplicate module overlap (`core/evolve/capability_map.py`), maintenance, and hard-fails incompatible licenses (e.g. non-commercial or anti-companion clauses).
- **Reporting (`core/evolve/reporting.py`)**: `generate_weekly_research_report()` / `write_weekly_research_report()` produce Markdown + JSON digests recording source links, license, pricing status, hardware profile, overlap, and adoption phase (`suggest_sandbox_eval`, `watch_and_defer`, `reject_license_or_risk`), verified via Workflow A (`tools/test_prompt4_workflows.py`).
- **Safety Invariant**: `auto_install=False` is enforced — discovered repositories/packages are never installed or executed automatically.

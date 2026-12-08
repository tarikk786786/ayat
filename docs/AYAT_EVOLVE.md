# AYAT EVOLVE — Autonomous Intelligence & Self-Upgrade

**Date:** 2026-12-09 (Asia/Calcutta)  
**Branch:** `cursor/master-audit-architecture-705a`  
**Principle:** Permanent subsystem of AYAT’s brain/control plane — not a competing assistant.

## Mission

Discover · Research · Understand · Evaluate · Experiment · Adapt · Verify · Improve  

Discover technologies beyond “AI tools,” score them against AYAT’s real architecture, never blindly install viral projects, and only propose production changes behind approval + rollback.

## Architecture placement

```
AYAT
├── CORE BRAIN / MEMORY / CAPABILITIES / VOICE …
├── AYAT EVOLVE          ← this subsystem
│   ├── Global Discovery (wraps capability_discovery + source probes)
│   ├── Research Agents (logical roles; TaskEngine/ORIN workers — not 10 always-on LLMs)
│   ├── Capability Gap Analyzer
│   ├── Compatibility + Security/Licence scoring
│   ├── Knowledge store (SQLite evolve_*)
│   ├── Scheduler hooks (RoutineEngine / LOOP — Phase 2 wire)
│   ├── Sandbox / Integration engine (Phase 3+)
│   └── Evolve Dashboard
├── CONTROL PLANE (permissions, event_bus, ORIN autonomy)
└── GITHUB (experimental branches / PRs — Level 2–3)
```

## Autonomy levels

| Level | Allowed automatically | Requires approval |
|---|---|---|
| 1 | Discover, research, compare, document, score, recommend | — |
| 2 | Isolated sandbox installs, experimental branches, draft PRs | Production merge |
| 3 | — | Production code, credentials, destructive ops, major architecture |

**Phase 1 implements Level 1 only.** No production code mutation, no untrusted code execution on the live system.

## Scoring (weights = 100)

| Factor | Weight |
|---|---|
| Actual capability improvement | 25 |
| Compatibility with AYAT | 20 |
| Reliability / maturity | 15 |
| Low resource consumption | 15 |
| Security / privacy | 15 |
| Licence / maintenance | 10 |

Thresholds: **85+** strong candidate · **70–84** sandbox · **50–69** keep researching · **&lt;50** reject.  
Security or licence hard-fail overrides the total.

## Phased delivery

| Phase | Scope | Status |
|---|---|---|
| 0 | Architecture audit vs repo | Done |
| **1** | Knowledge store, multi-source discovery, capability map, scoring, APIs, Evolve dashboard, Level-1 run | **This delivery** |
| 2 | Daily/weekly scheduler via RoutineEngine + ORIN LOOP; Hacker News / arXiv connectors; deep research via TaskEngine `researcher` | Next |
| 3 | Docker sandbox experiments; draft PR preparation; security scanners (Snyk/Nox evaluated) | Later |
| 4 | Controlled Level-2 automation + monthly evolution review | Later |

## Reuse (do not duplicate)

- `core/capability_discovery.py` — GitHub / HF / npm / PyPI / local  
- `core/tasks/research.py` + `agents/researcher.md` — deep research stages  
- `core/orin_control_plane.py` — NOVA / LOOP / DASH roles  
- `core/event_bus.py` — audit topics  
- `core/ayat_store.py` / `migrations.py` — SQLite  

## Explicit non-goals (Phase 1)

- Installing LangGraph / LiteLLM / DeerFlow as primaries  
- Fake “searched X/Twitter/YouTube” when APIs unavailable  
- Auto-merging to `main`  
- Running untrusted repo code on production  

## Module map

| Path | Role |
|---|---|
| `core/evolve/` | Façade + store + discovery + scoring + capability map + pipeline |
| `/api/evolve/*` | Status, candidates, run, approve/reject proposal |
| Evolve dashboard panel | Web OS section |

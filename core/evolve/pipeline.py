"""AYAT EVOLVE Level-1 pipeline: discover → score → persist → notify.

Never installs packages or mutates production code.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from core.evolve.capability_map import existing_module_hints, refresh_capability_map
from core.evolve.discovery import run_discovery
from core.evolve.scoring import score_discovery
from core.evolve.store import list_candidates, list_runs, record_run, set_candidate_status, upsert_candidate
from core.migrations import DB_PATH


def _publish(topic: str, payload: dict[str, Any]) -> None:
    try:
        from core.event_bus import publish
        publish(topic, "ayat_evolve", payload)
    except Exception:
        pass


def run_level1_cycle(
    queries: list[str] | None = None,
    *,
    include_remote: bool = True,
    db_path: Path = DB_PATH,
) -> dict[str, Any]:
    """Execute one Level-1 Evolve cycle and return a report."""
    refresh_capability_map()
    known = existing_module_hints()
    discovery = run_discovery(queries, include_remote=include_remote)

    shortlisted = 0
    rejected = 0
    researching = 0
    saved: list[dict[str, Any]] = []

    for item in discovery.get("items") or []:
        scored = score_discovery(item, known_modules=known)
        row = {
            **item,
            "category": scored["category"],
            "ayat_module": scored["ayat_module"],
            "score_total": scored["score_total"],
            "scores": scored["scores"],
            "why_ayat": scored["why_ayat"],
            "status": scored["status"],
            "decision_note": scored["decision"],
            "raw": {**item.get("raw", {}), "scoring": scored},
        }
        saved_row = upsert_candidate(row, db_path=db_path)
        saved.append({"id": saved_row.get("id"), "name": saved_row.get("name"), "score": saved_row.get("score_total"), "status": saved_row.get("status")})
        st = scored["status"]
        if st == "shortlisted":
            shortlisted += 1
            _publish("evolve.shortlisted", {"id": saved_row.get("id"), "name": saved_row.get("name"), "score": scored["score_total"]})
        elif st == "rejected":
            rejected += 1
        else:
            researching += 1
        _publish("evolve.discovered", {"id": saved_row.get("id"), "name": item.get("name"), "source": item.get("source")})

    summary = {
        "discovered": len(saved),
        "shortlisted": shortlisted,
        "researching": researching,
        "rejected": rejected,
        "capability_modules": len(known),
        "autonomy_level": 1,
        "note": "Level 1 only — no installs, no production code changes, no fabricated benchmarks.",
    }
    run = record_run(
        "level1_cycle",
        "COMPLETED",
        discovery.get("sources_health") or {},
        summary,
        db_path=db_path,
    )
    _publish("evolve.run_complete", {"run_id": run["id"], **summary})

    try:
        from core.ayat_store import push_notification
        push_notification(
            "AYAT Evolve",
            f"Level-1 cycle: {summary['discovered']} finds · {shortlisted} shortlisted · {rejected} rejected",
            "INFO",
            "EVOLVE",
            db_path=db_path,
        )
    except Exception:
        pass

    return {
        "ok": True,
        "run": run,
        "summary": summary,
        "sources_health": discovery.get("sources_health"),
        "coverage": discovery.get("coverage"),
        "candidates_sample": saved[:25],
        "queries": discovery.get("queries"),
    }


def system_status(db_path: Path = DB_PATH) -> dict[str, Any]:
    from core.evolve.discovery import source_coverage

    caps = refresh_capability_map()
    return {
        "ok": True,
        "system": "AYAT EVOLVE",
        "phase": 1,
        "autonomy_level": 1,
        "motto": "Discover · Research · Understand · Evaluate · Experiment · Adapt · Verify · Improve",
        "candidates": {
            "all": len(list_candidates(limit=200, db_path=db_path)),
            "shortlisted": len(list_candidates(status="shortlisted", limit=200, db_path=db_path)),
            "researching": len(list_candidates(status="researching", limit=200, db_path=db_path)),
            "rejected": len(list_candidates(status="rejected", limit=200, db_path=db_path)),
        },
        "capability_map": caps,
        "recent_runs": list_runs(limit=8, db_path=db_path),
        "coverage": source_coverage(),
        "roles": [
            "Trend Scout", "GitHub Analyst", "Model Researcher", "API & MCP Scout",
            "Voice Researcher", "Brain Architect", "Security Analyst", "Performance Engineer",
            "UI Researcher", "Integration Engineer", "Independent Reviewer",
        ],
        "honesty": [
            "Phase 1 does not execute untrusted code or change production automatically.",
            "Unavailable social sources are marked NOT_SEARCHED.",
            "Scores are heuristic until sandbox benchmarks exist.",
        ],
    }


def decide_candidate(cid: str, approve: bool, note: str = "", db_path: Path = DB_PATH) -> dict[str, Any]:
    """Human review gate for shortlisted items. Approval ≠ production install."""
    status = "approved_for_sandbox" if approve else "rejected"
    row = set_candidate_status(cid, status, note=note or ("Approved for future sandbox" if approve else "Rejected by reviewer"), db_path=db_path)
    if not row:
        return {"ok": False, "error": "Candidate not found"}
    _publish("evolve.decision", {"id": cid, "status": status, "note": note})
    return {
        "ok": True,
        "candidate": row,
        "note": "Approval queues a sandbox experiment in Phase 3 — it does not modify production code.",
    }

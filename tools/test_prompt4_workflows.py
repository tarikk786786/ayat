"""Prompt 4 Acceptance Workflows A-F End-to-End Verification."""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def workflow_a_research() -> None:
    """Workflow A: Discover/score candidate, verify license/overlap, emit proposal without auto-install."""
    from core.evolve.reporting import generate_weekly_research_report, write_weekly_research_report
    from core.evolve.scoring import score_discovery

    candidate = {
        "name": "faster-whisper-vad-helper",
        "source": "GitHub",
        "type": "repository",
        "url": "https://github.com/example/faster-whisper-vad-helper",
        "license": "MIT",
        "description": "Lightweight MIT helper for Hinglish speech activity segmentation",
        "stars": 420,
    }
    scored = score_discovery(candidate)
    assert scored["hard_fail"] is None
    assert scored["score_total"] > 0

    merged = [{**candidate, **scored, "status": "discovered"}]
    with tempfile.TemporaryDirectory() as tmp:
        res = write_weekly_research_report(output_dir=Path(tmp), candidates=merged)
        assert res["ok"] is True and res["auto_install"] is False
        assert Path(res["path"]).is_file()
        assert candidate["url"] in res["markdown"]
    print("PASS  Workflow A: Research evaluation & safe weekly proposal")


def workflow_b_self_analysis_sandbox() -> None:
    """Workflow B: Repo scan -> isolated sandbox branch patch -> diff + compile test + security."""
    from core.self_engineering import scan_repository, stage_sandbox_patch_workflow

    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp) / "sample_repo"
        (repo / "core").mkdir(parents=True)
        (repo / "core" / "__init__.py").write_text("", encoding="utf-8")
        (repo / "core" / "broken.py").write_text("from core import missing_helper\n", encoding="utf-8")

        scan = scan_repository(repo)
        assert scan["ok"] is False and any(b["missing_import"] == "core.missing_helper" for b in scan["broken_imports"])

        subprocess.run(["git", "init", "-q"], cwd=str(repo), check=True)
        subprocess.run(["git", "-C", str(repo), "add", "-A"], check=True)
        subprocess.run(
            ["git", "-C", str(repo), "-c", "user.name=AYAT", "-c", "user.email=ayat@local", "commit", "-q", "-m", "init"],
            check=True,
        )

        staged = stage_sandbox_patch_workflow(
            "Repair broken helper import",
            "core/broken.py",
            'def fixed_helper() -> str:\n    return "ok"\n',
            repo_dir=repo,
        )
        assert staged["ok"] is True
        assert staged["branch"].startswith("ayat-evolve/")
        assert staged["tests_passed"] is True
        assert staged["security_ok"] is True
        assert staged["requires_approval_to_merge"] is True
        assert "+def fixed_helper()" in staged["diff"]
    print("PASS  Workflow B: Self-analysis broken-import repair in isolated branch")


def workflow_c_skill_creation() -> None:
    """Workflow C: Draft skill -> validate safety -> approve/promote -> verify registration."""
    from core.ayat_intelligence import draft_learned_skill, promote_skill_draft

    with tempfile.TemporaryDirectory() as tmp:
        os.environ["AYAT_DATA_DIR"] = tmp
        db = Path(tmp) / "skills.db"
        draft = draft_learned_skill(
            "Workflow C Health Brief",
            "Inspect runtime performance telemetry cleanly",
            triggers=["health brief"],
            steps=["Read runtime performance metrics", "Summarize CPU and RAM"],
            verified_tools=["system_telemetry"],
            db_path=db,
        )
        assert draft["ok"] is True and draft["status"] == "STAGED"

        # Cleanup skills folder inside temp AYAT_DATA_DIR
        skills_dir = ROOT / "skills"
        promoted = promote_skill_draft(draft["id"], db_path=db)
        assert promoted["ok"] is True
        slug = draft["slug"]
        # Clean up created temporary skill files under repo skills/ if written there
        json_p = skills_dir / f"{slug}.json"
        md_dir = skills_dir / slug
        assert json_p.exists() or md_dir.exists()
        if json_p.exists():
            json_p.unlink()
        if md_dir.exists():
            shutil.rmtree(md_dir, ignore_errors=True)
    print("PASS  Workflow C: Dynamic skill drafting, validation & approval promotion")


def workflow_d_provider_recovery(monkey_env_cleanup: bool = True) -> None:
    """Workflow D: Failed primary provider triggers cooldown + automatic fallback switch."""
    from core.brain_orchestrator import get_orchestrator, select_resilient_provider

    old_openai = os.environ.get("OPENAI_API_KEY")
    old_ollama = os.environ.get("OLLAMA_BASE_URL")
    try:
        os.environ["OPENAI_API_KEY"] = "sk-test-dummy-fallback-key"
        os.environ["OLLAMA_BASE_URL"] = "http://127.0.0.1:11434/v1"
        orch = get_orchestrator()
        orch._cooldowns.clear()

        def _fake_probe(cand: dict) -> dict:
            if cand["id"] == "openai":
                return {"ok": False, "error": "HTTP 503 overloaded"}
            if cand["id"] == "ollama":
                return {"ok": True}
            return {"ok": False, "error": "unavailable"}

        res = select_resilient_provider("coding", preferred="openai", probe_fn=_fake_probe)
        assert res["ok"] is True
        assert res["provider"]["id"] == "ollama"
        assert any(f["provider"] == "openai" for f in res["failed_attempts"])
    finally:
        if old_openai is None:
            os.environ.pop("OPENAI_API_KEY", None)
        else:
            os.environ["OPENAI_API_KEY"] = old_openai
        if old_ollama is None:
            os.environ.pop("OLLAMA_BASE_URL", None)
        else:
            os.environ["OLLAMA_BASE_URL"] = old_ollama
    print("PASS  Workflow D: Provider failure detection & automatic fallback")


def workflow_e_persistent_task() -> None:
    """Workflow E: Queue workflow -> checkpoint -> pause -> reload from SQLite -> resume."""
    from core.autonomous_runtime import (
        cancel_workflow,
        create_workflow,
        get_workflow,
        pause_workflow,
        resource_guard,
        resume_workflow,
        save_checkpoint,
    )

    with tempfile.TemporaryDirectory() as tmp:
        db = Path(tmp) / "autonomy.db"
        created = create_workflow("Verify full integration", mode="supervised", db_path=db)
        assert created["ok"] is True
        wf_id = created["workflow"]["id"]

        cp = save_checkpoint(wf_id, 1, {"step1": "scanned"}, evidence="Scanned 213 modules", db_path=db)
        assert cp["ok"] is True and cp["workflow"]["current_step"] == 1

        paused = pause_workflow(wf_id, reason="Restart simulation", db_path=db)
        assert paused["ok"] is True and paused["workflow"]["status"] == "PAUSED"

        restored = get_workflow(wf_id, db_path=db)
        assert restored is not None
        assert restored["status"] == "PAUSED"
        assert restored["checkpoint"]["step1"] == "scanned"

        guard = resource_guard(db_path=db)
        assert guard["ok"] is True
        resumed = resume_workflow(wf_id, db_path=db)
        assert resumed["ok"] is True and resumed["workflow"]["status"] == "RUNNING"

        cancelled = cancel_workflow(wf_id, reason="Test cleanup", db_path=db)
        assert cancelled["ok"] is True and cancelled["workflow"]["status"] == "CANCELLED"
    print("PASS  Workflow E: Persistent workflow checkpoint, pause & restart recovery")


def workflow_f_proactive_assistance() -> None:
    """Workflow F: Real paused workflow triggers notification respecting quiet hours."""
    from core.autonomous_runtime import create_workflow, pause_workflow
    from core.ayat_store import list_notifications
    from core.proactive import evaluate_proactive_signals

    with tempfile.TemporaryDirectory() as tmp:
        db = Path(tmp) / "proactive.db"
        created = create_workflow("Pending proactive check", mode="supervised", db_path=db)
        wf_id = created["workflow"]["id"]
        pause_workflow(wf_id, reason="Waiting for daytime", db_path=db)

        quiet = evaluate_proactive_signals(
            now_hhmm="23:30",
            settings_override={"enabled": True, "paused": False, "quiet_hours": "23:00-07:00"},
            db_path=db,
        )
        assert quiet["status"] == "SUPPRESSED_QUIET_HOURS"
        assert list_notifications(db_path=db) == []

        daytime = evaluate_proactive_signals(
            now_hhmm="14:00",
            settings_override={"enabled": True, "paused": False, "quiet_hours": "23:00-07:00"},
            db_path=db,
        )
        assert daytime["status"] == "DELIVERED" and len(daytime["delivered"]) >= 1
        notifs = list_notifications(db_path=db)
        assert any("Paused Autonomous Workflow" in n["title"] for n in notifs)
    print("PASS  Workflow F: Proactive notification honors quiet hours & real state")


if __name__ == "__main__":
    workflow_a_research()
    workflow_b_self_analysis_sandbox()
    workflow_c_skill_creation()
    workflow_d_provider_recovery()
    workflow_e_persistent_task()
    workflow_f_proactive_assistance()
    print("\nALL PROMPT 4 WORKFLOWS A-F PASSED")

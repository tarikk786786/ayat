"""Verification for M10-M11 Self-Engineering & Continuous Research."""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def test_self_engineering_scan_and_safety_modes() -> None:
    from core.self_engineering import plan_or_execute_improvement, scan_repository

    real_scan = scan_repository(ROOT)
    assert real_scan["module_count"] >= 40
    assert real_scan["syntax_errors"] == []

    # Synthetic broken import detection
    with tempfile.TemporaryDirectory() as tmp:
        td = Path(tmp)
        (td / "core").mkdir()
        (td / "core" / "__init__.py").write_text("", encoding="utf-8")
        (td / "core" / "bad_mod.py").write_text("from core import nonexistent_xyz\n", encoding="utf-8")
        syn = scan_repository(td)
        assert syn["ok"] is False
        assert any(b["missing_import"] == "core.nonexistent_xyz" for b in syn["broken_imports"])

    # 3-mode safety enforcement
    s1 = plan_or_execute_improvement("Fix prompt trimming", mode="suggest_only", target_files=["core/brain_orchestrator.py"])
    assert s1["ok"] is True and s1["status"] == "SUGGESTION_ONLY" and s1["writes_permitted"] is False

    s2 = plan_or_execute_improvement("Isolate voice fix", mode="sandbox_branch", target_files=["core/voice_pipeline.py"])
    assert s2["ok"] is True and s2["status"] == "SANDBOX_BRANCH_PLAN" and s2["branch"].startswith("ayat-evolve/")

    s3_blocked = plan_or_execute_improvement("Apply fix", mode="approved_execute", target_files=["core/voice_pipeline.py"], approved=False)
    assert s3_blocked["ok"] is False and s3_blocked["status"] == "APPROVAL_REQUIRED"

    s3_ok = plan_or_execute_improvement("Apply fix", mode="approved_execute", target_files=["core/voice_pipeline.py"], approved=True)
    assert s3_ok["ok"] is True and s3_ok["writes_permitted"] is True

    sec_block = plan_or_execute_improvement("Edit keys", mode="approved_execute", target_files=["config/api_keys.json"], approved=True)
    assert sec_block["ok"] is False and sec_block["status"] == "BLOCKED_PROTECTED_PATH"
    print("PASS: self_engineering scan & 3-mode safety gate")


def test_continuous_research_weekly_report() -> None:
    from core.evolve import generate_weekly_research_report

    sample = [
        {
            "name": "faster-whisper",
            "category": "voice",
            "source": "GitHub",
            "url": "https://github.com/SYSTRAN/faster-whisper",
            "license": "MIT",
            "description": "Fast CTranslate2 Whisper inference on CPU/GPU",
            "score_total": 82.0,
            "status": "discovered",
            "why_ayat": "Local low-latency speech recognition",
            "ayat_module": "core/voice_pipeline.py",
        },
        {
            "name": "restricted-model",
            "category": "voice",
            "source": "Hugging Face",
            "url": "https://huggingface.co/example/restricted",
            "license": "Non-Commercial Only",
            "description": "Restricted license",
            "score_total": 12.0,
            "status": "rejected",
            "why_ayat": "License blocked",
            "ayat_module": "",
        },
    ]
    report = generate_weekly_research_report(candidates=sample)
    assert report["ok"] is True and report["auto_install"] is False
    assert len(report["entries"]) == 2
    assert report["entries"][0]["pricing"] == "free_open_source"
    assert report["entries"][1]["recommended_phase"] == "reject_license_or_risk"
    assert "| Candidate |" in report["markdown"]
    assert "https://github.com/SYSTRAN/faster-whisper" in report["markdown"]
    print("PASS: continuous research weekly report")


if __name__ == "__main__":
    test_self_engineering_scan_and_safety_modes()
    test_continuous_research_weekly_report()
    print("\nALL M10-M11 SELF-ENGINEERING & RESEARCH TESTS PASSED")

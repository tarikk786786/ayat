"""Phase D: capability lifecycle state machine + smoke → HEALTH_CHECKED."""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def test_illegal_transition_rejected():
    from core.capability_lifecycle import ensure_capability, transition

    with tempfile.TemporaryDirectory() as tmp:
        db = Path(tmp) / "ayat.db"
        ensure_capability("demo_cap", initial_state="DISCOVERED", db_path=db)
        bad = transition("demo_cap", "ENABLED", evidence={"x": 1}, db_path=db)
        assert bad["ok"] is False
        assert "Illegal transition" in bad["error"]


def test_evidence_required():
    from core.capability_lifecycle import ensure_capability, transition

    with tempfile.TemporaryDirectory() as tmp:
        db = Path(tmp) / "ayat.db"
        ensure_capability("demo_cap", initial_state="DISCOVERED", db_path=db)
        missing = transition("demo_cap", "VERIFIED", evidence={}, db_path=db)
        assert missing["ok"] is False
        assert "requires evidence" in missing["error"]
        ok = transition(
            "demo_cap",
            "VERIFIED",
            evidence={"checksum": "abc"},
            db_path=db,
        )
        assert ok["ok"] is True
        assert ok["state"] == "VERIFIED"


def test_health_checked_needs_smoke_ok():
    from core.capability_lifecycle import ensure_capability, transition

    with tempfile.TemporaryDirectory() as tmp:
        db = Path(tmp) / "ayat.db"
        ensure_capability("demo_cap", initial_state="INSTALLED", db_path=db)
        denied = transition(
            "demo_cap",
            "HEALTH_CHECKED",
            evidence={"note": "no smoke"},
            db_path=db,
        )
        assert denied["ok"] is False
        passed = transition(
            "demo_cap",
            "HEALTH_CHECKED",
            evidence={"smoke_ok": True, "smoke_status": "SMOKE_PASSED"},
            db_path=db,
        )
        assert passed["ok"] is True
        assert passed["state"] == "HEALTH_CHECKED"


def test_echo_skill_smoke_updates_lifecycle():
    from core.skill_registry import smoke_test_skill
    from core.capability_lifecycle import get_capability

    result = smoke_test_skill("ayat_echo_smoke")
    assert result["status"] == "SMOKE_PASSED"
    life = get_capability("ayat_echo_smoke")
    assert life is not None
    assert life["state"] == "HEALTH_CHECKED"
    assert life["evidence"].get("smoke_ok") is True


if __name__ == "__main__":
    test_illegal_transition_rejected()
    print("PASS: illegal transition rejected")
    test_evidence_required()
    print("PASS: evidence required")
    test_health_checked_needs_smoke_ok()
    print("PASS: health_checked needs smoke_ok")
    test_echo_skill_smoke_updates_lifecycle()
    print("PASS: echo skill smoke updates lifecycle")

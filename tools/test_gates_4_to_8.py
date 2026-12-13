"""tools/test_gates_4_to_8.py — Verification of Gates 4, 6, 7 & 8 from docs/06-verification-gates.md."""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core.brain_orchestrator import BrainOrchestrator
from core.migrations import MIGRATIONS, run_migrations
from core.orin_control_plane import AutonomyPolicyEngine
from core.voice_pipeline import voice_diagnostics
from core.voice_router import route_voice


def test_gate4_empty_db_migrations():
    with tempfile.TemporaryDirectory() as td:
        tmp_db = Path(td) / "fresh_ayat.db"
        res = run_migrations(tmp_db)
        assert res["ok"] and res["current_version"] == len(MIGRATIONS)
        assert len(res["newly_applied"]) == len(MIGRATIONS)
        # Second run must be idempotent
        res2 = run_migrations(tmp_db)
        assert res2["ok"] and res2["newly_applied"] == []


def test_gate6_least_privilege_policy():
    d = AutonomyPolicyEngine.authorize("DASH", "delete_system_logs", approved=False)
    assert not d["allowed"] and d["requires_approval"]


def test_gate7_deterministic_provider_failover_and_voice():
    orch = BrainOrchestrator()
    # Temporarily set dummy env keys in-memory only to verify deterministic failover order
    prev_g = os.environ.get("GROQ_API_KEY")
    prev_o = os.environ.get("OPENROUTER_API_KEY")
    try:
        os.environ["GROQ_API_KEY"] = "test-groq-key"
        os.environ["OPENROUTER_API_KEY"] = "test-or-key"
        c1 = orch.build_provider_chain()
        ids1 = [p["id"] for p in c1]
        assert "groq" in ids1 and "openrouter" in ids1

        # Simulate rate-limit / failure on Groq -> deterministic failover excludes groq
        orch.mark_cooldown("groq", seconds=30.0)
        c2 = orch.build_provider_chain()
        ids2 = [p["id"] for p in c2]
        assert "groq" not in ids2 and "openrouter" in ids2
    finally:
        if prev_g is None:
            os.environ.pop("GROQ_API_KEY", None)
        else:
            os.environ["GROQ_API_KEY"] = prev_g
        if prev_o is None:
            os.environ.pop("OPENROUTER_API_KEY", None)
        else:
            os.environ["OPENROUTER_API_KEY"] = prev_o

    # Voice diagnostics & female identity check
    vd = voice_diagnostics()
    assert "audio_devices" in vd and "catalog" in vd and "vexyl_tts" in vd and "stt_engines" in vd
    # Hinglish sample (contract: Hinglish/Urdu only) must route to the
    # preferred female Hinglish voice. The previous input "Namaste Tarik"
    # is detected as Indian English and correctly rejected as unsupported.
    r = route_voice("Namaste Tarik, kaise ho?", preferred_id="vexyl_divya")
    assert r["voice_id"] == "Divya", r

    from core.permission_broker import check_access, get_broker_inventory, set_permission_state
    inv = get_broker_inventory()
    assert inv["ok"] and len(inv["valid_states"]) == 10
    assert not check_access("camera")["allowed"]
    set_permission_state("camera", "granted")
    assert check_access("camera")["allowed"]
    set_permission_state("camera", "revoked")
    assert not check_access("camera")["allowed"]


if __name__ == "__main__":
    test_gate4_empty_db_migrations()
    print("PASS  test_gate4_empty_db_migrations")
    test_gate6_least_privilege_policy()
    print("PASS  test_gate6_least_privilege_policy")
    test_gate7_deterministic_provider_failover_and_voice()
    print("PASS  test_gate7_deterministic_provider_failover_and_voice")
    print("\nALL GATES 4-8 VERIFICATION TESTS PASSED")

"""Phase E: memory façade retrieve/write honesty."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def test_retrieve_personal_after_approved_write():
    from core.memory_facade import delete, retrieve, write

    written = write(
        "Tarik prefers Hinglish replies",
        domain="personal",
        key="phase_e_pref_test",
        category="preferences",
        approved=True,
    )
    assert written["ok"] is True, written
    hits = retrieve("Hinglish", domains=["personal"], limit=10)
    assert any("phase_e_pref_test" in h["id"] for h in hits), hits
    assert all("source" in h and "confidence" in h for h in hits)
    deleted = delete(written["id"], approved=True)
    assert deleted["ok"] is True


def test_personal_write_requires_approval():
    from core.memory_facade import write

    denied = write("secret preference", domain="personal", key="x", approved=False)
    assert denied["ok"] is False
    assert denied.get("status") == "APPROVAL_REQUIRED"


def test_shared_context_builder():
    from core.prompt_context import build_shared_context

    ctx = build_shared_context(user_text="hello", agent_id="NOVA")
    assert ctx["ok"] is True
    assert "researcher" in ctx["context"]
    assert ctx["chars"] >= 0


def test_specialist_profile_map_covers_agents():
    from core.orin_control_plane import list_specialist_profile_map

    rows = list_specialist_profile_map()
    by_id = {r["agent_id"]: r["task_engine_profile"] for r in rows}
    assert by_id["NOVA"] == "researcher"
    assert by_id["VESK"] == "executor"
    assert by_id["KIRA"] == "companion"
    assert by_id["DASH"] == "monitor"


if __name__ == "__main__":
    test_personal_write_requires_approval()
    print("PASS: approval required")
    test_retrieve_personal_after_approved_write()
    print("PASS: retrieve after write")
    test_shared_context_builder()
    print("PASS: shared context")
    test_specialist_profile_map_covers_agents()
    print("PASS: specialist map")

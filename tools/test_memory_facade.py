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

    live = build_shared_context(
        agent_id="KIRA",
        include_memory=False,
        include_routing=True,
        include_legacy_prompt_memory=True,
    )
    assert live["ok"] is True
    assert "companion" in live["context"]
    assert live["sources"]["orin_profile_map"] is True


def test_web_conversation_injects_shared_context():
    from core.conversation_engine import _load_system_prompt

    prompt = _load_system_prompt("Hinglish", "calm", user_text="hello", agent_id="VESK")
    assert "SPECIALIST ROUTING" in prompt
    assert "executor" in prompt


def test_specialist_profile_map_covers_agents():
    from core.orin_control_plane import list_specialist_profile_map

    rows = list_specialist_profile_map()
    by_id = {r["agent_id"]: r["task_engine_profile"] for r in rows}
    assert by_id["NOVA"] == "researcher"
    assert by_id["VESK"] == "executor"
    assert by_id["KIRA"] == "companion"
    assert by_id["DASH"] == "monitor"


def test_memory_conflict_duplicate_semantic_encryption():
    import tempfile
    from core.memory_facade import correct, delete, export_memory_bundle, purge_expired, retrieve, status, write

    with tempfile.TemporaryDirectory() as tmp:
        db = Path(tmp) / "mem.db"
        w1 = write(
            "Tarik prefers emerald and gold UI",
            domain="personal",
            key="m6_conflict_key",
            category="notes",
            approved=True,
            overwrite=True,
            db_path=db,
        )
        assert w1["ok"] is True

        # Conflict on same key with different value
        conf = write(
            "Tarik prefers neon red UI",
            domain="personal",
            key="m6_conflict_key",
            category="notes",
            approved=True,
            db_path=db,
        )
        assert conf["ok"] is False and conf["status"] == "CONFLICT_DETECTED"

        # Duplicate under different key
        dup = write(
            "Tarik prefers emerald and gold UI",
            domain="personal",
            key="m6_dup_key",
            category="notes",
            approved=True,
            db_path=db,
        )
        assert dup["ok"] is False and dup["status"] == "DUPLICATE_DETECTED"

        # Correction resolves conflict cleanly
        corr = correct(w1["id"], "Tarik prefers deep emerald and champagne gold", approved=True, db_path=db)
        assert corr["ok"] is True

        # Sensitive semantic memory encrypted at rest & decrypted on retrieve
        sem = write(
            "Private medical checkup reminder Friday",
            domain="semantic",
            key="m6_priv",
            approved=True,
            sensitivity="sensitive",
            db_path=db,
        )
        assert sem["ok"] is True and sem["encrypted"] is True
        hits = retrieve("checkup reminder", domains=["semantic"], limit=5, db_path=db)
        assert any("Private medical checkup" in h["text"] for h in hits), hits

        # Short term + export + purge + cleanup
        st = write("Active working note", domain="short_term", key="st1", ttl_seconds=60.0)
        assert st["ok"] is True
        exp = export_memory_bundle(db_path=db)
        assert exp["ok"] is True and exp["semantic_count"] >= 1
        assert status(db_path=db)["engines"]["local_semantic_sqlite"] is True
        purge_expired(db_path=db)
        assert delete(w1["id"], approved=True, db_path=db)["ok"] is True
        assert delete(sem["id"], approved=True, db_path=db)["ok"] is True


if __name__ == "__main__":
    test_personal_write_requires_approval()
    print("PASS: approval required")
    test_retrieve_personal_after_approved_write()
    print("PASS: retrieve after write")
    test_shared_context_builder()
    print("PASS: shared context")
    test_specialist_profile_map_covers_agents()
    print("PASS: specialist map")
    test_web_conversation_injects_shared_context()
    print("PASS: web conversation shared context")
    test_memory_conflict_duplicate_semantic_encryption()
    print("PASS: memory conflict, duplicate, semantic encryption, and export")

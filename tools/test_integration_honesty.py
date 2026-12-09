"""Honesty tests: automations execute, MCP statuses are not fake-CONNECTED, skills smoke-test."""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def test_automation_notify_executes():
    from core.ayat_store import create_automation, run_automation, list_notifications

    with tempfile.TemporaryDirectory() as tmp:
        db = Path(tmp) / "ayat.db"
        auto = create_automation(
            "Test Notify",
            "manual",
            "on_demand",
            {"type": "notify", "message": "Integration honesty ping"},
            db_path=db,
        )
        result = run_automation(auto["id"], db_path=db)
        assert result["ok"] is True
        assert result["status"] == "COMPLETED"
        assert result["executed"] == "notification"
        notes = list_notifications(db_path=db)
        assert any("Integration honesty ping" in (n.get("body") or "") for n in notes)


def test_automation_unsupported_does_not_fake_success():
    from core.ayat_store import create_automation, run_automation

    with tempfile.TemporaryDirectory() as tmp:
        db = Path(tmp) / "ayat.db"
        auto = create_automation(
            "Bad Action",
            "manual",
            "on_demand",
            {"type": "launch_rockets", "message": "nope"},
            db_path=db,
        )
        result = run_automation(auto["id"], db_path=db)
        assert result["ok"] is False
        assert result["status"] == "UNSUPPORTED_ACTION"


def test_automation_malformed_action_fails_cleanly():
    """Corrupt/legacy persisted payloads must not crash the API caller."""
    import sqlite3
    from core.ayat_store import create_automation, run_automation

    with tempfile.TemporaryDirectory() as tmp:
        db = Path(tmp) / "ayat.db"
        auto = create_automation(
            "Malformed Action",
            "manual",
            "on_demand",
            {"type": "notify", "message": "valid before corruption"},
            db_path=db,
        )
        conn = sqlite3.connect(str(db))
        try:
            conn.execute(
                "UPDATE automations SET action_json = ? WHERE id = ?",
                ('["not", "an", "object"]', auto["id"]),
            )
            conn.commit()
        finally:
            conn.close()

        result = run_automation(auto["id"], db_path=db)
        assert result["ok"] is False
        assert result["status"] == "INVALID_ACTION"
        assert "JSON object" in result["error"]


def test_mcp_statuses_are_honest():
    from core.ayat_store import get_conn, list_mcp_servers, normalize_mcp_statuses, toggle_mcp_server

    with tempfile.TemporaryDirectory() as tmp:
        db = Path(tmp) / "ayat.db"
        get_conn(db).close()  # seeds defaults
        normalize_mcp_statuses(db)
        servers = list_mcp_servers(db)
        assert servers
        for s in servers:
            assert s["status"] not in ("ACTIVE", "READY", "CONNECTED"), s
        # Enabling an external server still must not claim CONNECTED/ACTIVE.
        external = next(s for s in servers if s["transport"] != "internal")
        toggled = toggle_mcp_server(external["id"], True, db_path=db)
        assert toggled["ok"]
        assert toggled["status"] == "REGISTERED"


def test_skill_smoke_test_is_honest():
    from core.skill_registry import smoke_test_skill

    # Skills without a smoke probe must not claim tool execution.
    result = smoke_test_skill("test_cap", update_lifecycle=False)
    assert "checked" in result
    assert result["checked"]["executes_tools"] is False
    assert result["status"] == "NO_RUNTIME"


def test_skill_smoke_invoke_runs():
    from core.skill_registry import smoke_test_skill

    result = smoke_test_skill("ayat_echo_smoke")
    assert result["ok"] is True, result
    assert result["status"] == "SMOKE_PASSED"
    assert result["checked"]["executes_tools"] is True
    preview = str((result["checked"].get("smoke") or {}).get("result_preview") or "")
    assert "Assalamu Alaikum" in preview
    assert (result.get("lifecycle") or {}).get("state") == "HEALTH_CHECKED"


def test_orin_task_automation_awaits_approval_honestly():
    from core.ayat_store import create_automation, run_automation

    with tempfile.TemporaryDirectory() as tmp:
        db = Path(tmp) / "ayat.db"
        auto = create_automation(
            "Sensitive Orin",
            "manual",
            "on_demand",
            {
                "type": "orin_task",
                "title": "delete all project files permanently",
                "action": "delete",
                "agent_id": "VESK",
            },
            db_path=db,
        )
        result = run_automation(auto["id"], db_path=db)
        assert result["ok"] is True
        assert result["status"] == "TASK_AWAITING_APPROVAL"
        assert result["executed"] == "orin_task_created"
        assert result["dispatch"] == "awaiting_approval"
        assert result["task"]["status"] == "WAITING_APPROVAL"


def test_agent_profile_mapping_is_honest():
    from core.orin_control_plane import task_engine_profile_for

    nova_profile, nova_note = task_engine_profile_for("NOVA")
    assert nova_profile == "researcher"
    assert "researcher" in nova_note.lower()
    vesk_profile, vesk_note = task_engine_profile_for("VESK")
    assert vesk_profile == "executor"
    assert "executor" in vesk_note.lower()
    kira_profile, _kira_note = task_engine_profile_for("KIRA")
    assert kira_profile == "companion"
    dash_profile, _dash_note = task_engine_profile_for("DASH")
    assert dash_profile == "monitor"
    luma_profile, luma_note = task_engine_profile_for("LUMA")
    assert luma_profile == "general"
    assert "no vision" in luma_note.lower() or "general" in luma_note.lower()


if __name__ == "__main__":
    test_automation_notify_executes()
    print("PASS: automation notify executes")
    test_automation_unsupported_does_not_fake_success()
    print("PASS: unsupported automation fails honestly")
    test_automation_malformed_action_fails_cleanly()
    print("PASS: malformed automation action fails cleanly")
    test_mcp_statuses_are_honest()
    print("PASS: MCP statuses honest")
    test_skill_smoke_test_is_honest()
    print("PASS: skill smoke test honest")
    test_skill_smoke_invoke_runs()
    print("PASS: skill smoke invoke runs")
    test_orin_task_automation_awaits_approval_honestly()
    print("PASS: orin_task awaits approval honestly")
    test_agent_profile_mapping_is_honest()
    print("PASS: agent profile mapping honest")

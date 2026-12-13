"""Tests for M2 unified event bus & persistent permission broker."""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def test_unified_event_bus_persists_and_redacts():
    from core.event_bus import list_events, publish, subscribe, unsubscribe

    received = []
    subscribe(received.append)
    try:
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "events.db"
            ev = publish(
                "ayat.tool.executed",
                "mcp_gateway",
                {"token": "sk-1234567890abcdef1234567890", "tool": "read_file"},
                task_id="task_42",
                conversation_id="conv_7",
                action="read_file",
                status="ok",
                duration_ms=14.2,
                provider="local",
                approval_state="granted",
                summary="Read file safely",
                db_path=db,
            )
            assert ev["event_id"].startswith("evt_")
            assert ev["task_id"] == "task_42"
            assert ev["conversation_id"] == "conv_7"
            assert ev["component"] == "mcp_gateway"
            assert ev["approval_state"] == "granted"
            rows = list_events(limit=10, component="mcp_gateway", db_path=db)
            assert len(rows) == 1
            assert rows[0]["event_id"] == ev["event_id"]
            assert rows[0]["duration_ms"] == 14.2
            assert "sk-1234567890" not in str(rows[0])
            assert any(r["event_id"] == ev["event_id"] for r in received)
    finally:
        unsubscribe(received.append)


def test_permission_broker_persists_and_audits():
    from core.permission_broker import (
        check_access,
        get_broker_inventory,
        list_permission_audit,
        set_permission_state,
    )

    with tempfile.TemporaryDirectory() as tmp:
        db = Path(tmp) / "perm.db"
        inv = get_broker_inventory(db_path=db)
        assert inv["ok"] is True
        assert inv["capabilities"]["files"]["state"] == "granted"
        assert inv["capabilities"]["computer_control"]["state"] == "prompt"

        bad = set_permission_state("camera", "super_admin_hack", db_path=db)
        assert bad["ok"] is False

        res = set_permission_state(
            "camera",
            "granted",
            scope="single_capture",
            actor="tarik",
            detail="Approved camera snapshot",
            db_path=db,
        )
        assert res["ok"] is True
        assert res["state"] == "granted"

        acc = check_access("camera", db_path=db)
        assert acc["allowed"] is True
        assert acc["scope"] == "single_capture"

        audit = list_permission_audit(limit=10, db_path=db)
        assert len(audit) == 1
        assert audit[0]["capability"] == "camera"
        assert audit[0]["actor"] == "tarik"

        rev = set_permission_state("camera", "revoked", actor="tarik", db_path=db)
        assert rev["ok"] is True
        assert check_access("camera", db_path=db)["allowed"] is False


if __name__ == "__main__":
    test_unified_event_bus_persists_and_redacts()
    print("PASS: unified event bus persists, filters, and redacts")
    test_permission_broker_persists_and_audits()
    print("PASS: permission broker persists and audits grants")

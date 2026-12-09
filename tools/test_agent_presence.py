"""Agent presence board — derived statuses (agent-status-dashboard pattern)."""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def test_presence_board_idle_when_no_tasks():
    from core.orin_control_plane import agent_presence_board

    with tempfile.TemporaryDirectory() as tmp:
        db = Path(tmp) / "ayat.db"
        board = agent_presence_board(db_path=db)
        assert len(board) >= 7
        assert all(a["status"] == "idle" for a in board)
        assert all(a["stale"] is False for a in board)


def test_presence_board_waiting_after_sensitive_task():
    from core.orin_control_plane import agent_presence_board, create_task

    with tempfile.TemporaryDirectory() as tmp:
        db = Path(tmp) / "ayat.db"
        create_task("install something risky", agent_id="VESK", action="install", approved=False, db_path=db)
        board = agent_presence_board(db_path=db)
        vesk = next(a for a in board if a["id"] == "VESK")
        assert vesk["status"] == "waiting"
        assert vesk["task_name"]


if __name__ == "__main__":
    test_presence_board_idle_when_no_tasks()
    print("PASS: idle board")
    test_presence_board_waiting_after_sensitive_task()
    print("PASS: waiting after sensitive")

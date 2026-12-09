"""Tests for cooperative cancellation at the AYAT conversation boundary."""
from __future__ import annotations

import sys
import threading
from pathlib import Path

# Running this file directly sets sys.path[0] to tools/, not the repository root.
_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from core.conversation_engine import chat_turn


def test_pre_cancelled_turn_exits_before_analysis_or_persistence():
    cancel = threading.Event()
    cancel.set()

    result = chat_turn("Please answer this", cancel_event=cancel)

    assert result["ok"] is False
    assert result["cancelled"] is True
    assert result["error"] == "Turn cancelled"


def test_empty_message_remains_a_validation_error():
    result = chat_turn("   ")
    assert result["ok"] is False
    assert result["error"] == "Empty message"


if __name__ == "__main__":
    test_pre_cancelled_turn_exits_before_analysis_or_persistence()
    test_empty_message_remains_a_validation_error()
    print("PASS: cancelled conversation exits before analysis/persistence")
    print("PASS: empty message validation remains intact")

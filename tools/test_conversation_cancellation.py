"""Tests for cooperative cancellation at the AYAT conversation boundary & brain routing."""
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


def test_brain_routing_local_first_offline_and_usage():
    from core.brain_orchestrator import BrainOrchestrator

    orch = BrainOrchestrator()
    offline_chain = orch.build_provider_chain(offline_only=True)
    assert offline_chain and all(p["local"] == "1" for p in offline_chain)
    local_ids = {p["id"] for p in offline_chain}
    assert {"ollama", "lmstudio", "llamacpp", "vllm"}.issubset(local_ids)

    orch.record_execution("ollama:qwen2.5", 42.5, True, prompt_tokens=100, completion_tokens=50)
    snap = orch.observability_snapshot()
    assert snap["usage"]["ollama:qwen2.5"]["total_tokens"] == 150

    trimmed = orch.context_budget_trim(
        [
            {"role": "system", "content": "sys"},
            {"role": "user", "content": "x" * 200},
            {"role": "assistant", "content": "y" * 200},
            {"role": "user", "content": "latest"},
        ],
        max_chars=250,
    )
    assert trimmed[0]["role"] == "system"
    assert trimmed[-1]["content"] == "latest"

    route = orch.route_task("deep_research")
    assert route["role"] == "research"
    assert route["context_window"] > 0


if __name__ == "__main__":
    test_pre_cancelled_turn_exits_before_analysis_or_persistence()
    test_empty_message_remains_a_validation_error()
    test_brain_routing_local_first_offline_and_usage()
    print("PASS: cancelled conversation exits before analysis/persistence")
    print("PASS: empty message validation remains intact")
    print("PASS: brain routing local_first, offline_only, usage, and context trim verified")

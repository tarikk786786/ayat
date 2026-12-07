"""tools/test_brain_and_factory.py — Evaluation & Integration Suite for AYAT Brain & Factory."""
from __future__ import annotations

import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def test_10_task_routing_and_cooldown_fallback():
    from core.brain_orchestrator import TASK_ROUTING_TABLE, BrainOrchestrator
    orch = BrainOrchestrator()
    assert len(TASK_ROUTING_TABLE) == 10
    for task_type in TASK_ROUTING_TABLE:
        r = orch.route_task(task_type)
        assert r["selected_model"] in r["fallback_chain"]

    # Cooldown fallback check
    first = orch.route_task("coding")["selected_model"]
    orch.mark_cooldown(first, seconds=30.0)
    second = orch.route_task("coding")["selected_model"]
    assert second != first, f"Expected fallback from {first}, got {second}"


def test_safety_permission_and_observability():
    from core.brain_orchestrator import BrainOrchestrator
    orch = BrainOrchestrator()
    deny = orch.validate_tool_permission("delete_file", approved=False)
    assert deny["requires_approval"] is True and deny["allowed"] is False

    allow = orch.validate_tool_permission("delete_file", approved=True)
    assert allow["allowed"] is True

    safe = orch.validate_tool_permission("open_app")
    assert safe["requires_approval"] is False and safe["allowed"] is True

    orch.record_execution("gemini-2.5-flash", 142.5, ok=True)
    snap = orch.observability_snapshot()
    assert snap["model_metrics"]["gemini-2.5-flash"]["calls"] == 1
    assert len(snap["recent_audit"]) == 3


def test_capability_factory_lifecycle():
    from core.capability_factory import (
        create_skill, delete_skill, rollback_skill, set_skill_enabled,
    )
    r1 = create_skill("test_uptime_probe", "Monitor HTTP uptime", category="Monitoring")
    assert r1["ok"] and r1["version"] == "1.0.0"

    r2 = create_skill("test_uptime_probe", "Monitor HTTP uptime v2", category="Monitoring")
    assert r2["ok"] and r2["version"] == "1.0.1"

    dis = set_skill_enabled("test_uptime_probe", False)
    assert dis["ok"] and dis["enabled"] is False

    rb = rollback_skill("test_uptime_probe")
    assert rb["ok"] and rb["restored_version"] == "1.0.0"

    dl = delete_skill("test_uptime_probe")
    assert dl["ok"]
    # Clean up test artifact directory
    import shutil
    for d in (ROOT / "skills" / "test_uptime_probe", ROOT / "skills" / ".history" / "test_uptime_probe"):
        if d.exists():
            shutil.rmtree(d)


def test_fastapi_endpoints():
    from starlette.testclient import TestClient
    from dashboard.server import DashboardServer

    srv = DashboardServer()
    app = srv._build_app()
    client = TestClient(app)

    h = client.get("/api/health")
    assert h.status_code == 200 and h.json()["product"] == "AYAT"

    unauth = client.get("/api/brain/status")
    assert unauth.status_code == 401

    tok = "test-ayat-token"
    srv._tokens[tok] = time.time()
    auth = client.get("/api/brain/status", headers={"Authorization": f"Bearer {tok}"})
    assert auth.status_code == 200 and len(auth.json()["roles"]) == 8

    emo = client.post("/api/emotion/analyze", json={"text": "I am grateful today"}, headers={"Authorization": f"Bearer {tok}"})
    assert emo.status_code == 200 and emo.json()["primary_emotion"] == "gratitude"


if __name__ == "__main__":
    tests = [
        test_10_task_routing_and_cooldown_fallback,
        test_safety_permission_and_observability,
        test_capability_factory_lifecycle,
        test_fastapi_endpoints,
    ]
    for fn in tests:
        fn()
        print(f"PASS  {fn.__name__}")
    print(f"\nALL {len(tests)}/{len(tests)} BRAIN & FACTORY TESTS PASSED")

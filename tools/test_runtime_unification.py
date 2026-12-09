"""End-to-end verification for Prompt 3 runtime unification, WebSocket event broadcast,
frontend-to-backend route completeness, project index incremental caching, and self-healing.
"""
from __future__ import annotations

import pathlib
import re
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from fastapi.testclient import TestClient
from dashboard.server import DashboardServer


def test_all_frontend_api_routes_registered() -> None:
    srv = DashboardServer()
    app = srv._build_app()
    registered = {getattr(r, "path", "") for r in app.routes if getattr(r, "path", "")}

    fe_apis: set[str] = set()
    for p in (ROOT / "dashboard/web/src").rglob("*.ts*"):
        txt = p.read_text(encoding="utf-8", errors="replace")
        for m in re.findall(r"['\"`](/api/[a-zA-Z0-9_/\-\{\}\$]+)", txt):
            base = m.split("?")[0].split("${")[0].rstrip("/")
            fe_apis.add(base)

    missing = []
    for u in sorted(fe_apis):
        ok = any(
            r == u or r.startswith(u + "/") or re.sub(r"\{[^}]+\}", "*", r).startswith(u)
            for r in registered
        )
        if not ok:
            missing.append(u)
    assert not missing, f"Frontend fetches unregistered backend routes: {missing}"
    print(f"PASS  all {len(fe_apis)} frontend API routes match registered backend routes (0 missing)")


def test_islamic_logs_and_realtime_ws_event_bus() -> None:
    from core import event_bus

    srv = DashboardServer()
    app = srv._build_app()
    tok = "ws-unify-tok"
    srv._tokens[tok] = time.time()
    client = TestClient(app)
    headers = {"Authorization": f"Bearer {tok}"}

    # 1. /api/islamic wired cleanly
    ri = client.get("/api/islamic?category=Quran", headers=headers)
    assert ri.status_code == 200
    di = ri.json()
    assert di["ok"] is True and di["hijri"] and di["qibla"]["bearing_deg"] > 0 and di["entries"]

    # 2. Live WebSocket receives event_bus.publish frames
    with client.websocket_connect(f"/ws?token={tok}") as ws:
        hello = ws.receive_json()
        assert hello["type"] == "hello"
        ev = event_bus.publish(
            "runtime.unification_probe",
            "test_runtime_unification",
            {"probe": True},
            action="ws_probe",
            status="COMPLETED",
            summary="WS probe event verified",
        )
        seen = None
        for _ in range(15):
            msg = ws.receive_json()
            if msg.get("type") == "event" and (msg.get("event") or {}).get("event_id") == ev["event_id"]:
                seen = msg["event"]
                break
        assert seen is not None, "Did not receive live event_bus event over /ws"

    # 3. Unified /api/logs includes event_bus events
    rl = client.get("/api/logs?limit=25", headers=headers)
    assert rl.status_code == 200
    details = [e.get("detail", "") for e in rl.json().get("events", [])]
    assert any("WS probe event verified" in d for d in details)
    print("PASS  /api/islamic, unified /api/logs, and real-time /ws <- event_bus delivery")


def test_project_index_incremental_and_self_heal() -> None:
    from core.project_index import query_project_index, refresh_project_index
    from core.self_engineering import diagnose_and_heal

    with tempfile.TemporaryDirectory() as tmp:
        idx_path = Path(tmp) / "project_index.json"
        first = refresh_project_index(ROOT, index_path=idx_path)
        assert first["ok"] is True and first["cached"] is False
        assert first["repository_scan"]["module_count"] >= 40
        assert len(first["api_routes"]) >= 40

        second = refresh_project_index(ROOT, index_path=idx_path)
        assert second["cached"] is True and second["reindexed_files"] == 0

        q = query_project_index("brain", index_path=idx_path)
        assert q["matches"]["api_routes"]

    srv = DashboardServer()
    app = srv._build_app()
    tok = "heal-tok"
    srv._tokens[tok] = time.time()
    client = TestClient(app)
    headers = {"Authorization": f"Bearer {tok}"}

    rp = client.get("/api/intelligence/performance", headers=headers)
    assert rp.status_code == 200 and rp.json().get("process_rss_mb", 0) > 0

    rs = client.get("/api/intelligence/security-audit", headers=headers)
    assert rs.status_code == 200 and rs.json().get("high_severity_count") == 0

    rh = client.post("/api/intelligence/self-heal", headers=headers, json={"auto_fix": True})
    assert rh.status_code == 200 and rh.json()["ok"] is True
    assert rh.json()["repairs_applied"]
    print("PASS  incremental project index + /api/intelligence/performance, security-audit, self-heal")


if __name__ == "__main__":
    test_all_frontend_api_routes_registered()
    test_islamic_logs_and_realtime_ws_event_bus()
    test_project_index_incremental_and_self_heal()
    print("\nALL PROMPT 3 RUNTIME UNIFICATION TESTS PASSED")

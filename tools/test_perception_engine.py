"""tools/test_perception_engine.py — Acceptance Verification for AYAT Perception Engine."""
from __future__ import annotations

import socket
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import uvicorn
from playwright.sync_api import sync_playwright
from starlette.testclient import TestClient

from core.perception_engine import (
    associate_speakers,
    capture_camera_observation,
    emergency_perception_stop,
    enroll_speaker,
    get_perception_status,
    purge_perception_history,
    set_perception_controls,
)
from dashboard.server import DashboardServer


def test_perception_units():
    emergency_perception_stop()
    # Camera capture must reject when disabled
    c_blk = capture_camera_observation()
    assert not c_blk["ok"] and c_blk["status"] == "PERMISSION_DENIED"

    # Independent toggles
    s1 = set_perception_controls(camera_enabled=True, mic_enabled=False)
    assert s1["controls"]["camera_enabled"] and not s1["controls"]["mic_enabled"]
    s2 = set_perception_controls(camera_enabled=False, mic_enabled=True)
    assert not s2["controls"]["camera_enabled"] and s2["controls"]["mic_enabled"]

    # Uncertain & associated speaker tests
    u = associate_speakers({"temp_id": "speaker_anon_1"}, [])
    assert u["ok"] and u["classification"] == "UNCERTAIN" and u["target"] == "UNKNOWN"

    a = associate_speakers({"temp_id": "speaker_anon_1"}, [{"speaker_id": "speaker_anon_2", "mouth_motion": 0.8, "gaze_target": "AYAT"}])
    assert a["ok"] and a["classification"] == "ASSOCIATED" and a["speaker_id"] == "speaker_anon_2"

    # Explicit consent guard
    en_blk = enroll_speaker("spk_tarik", "Tarik", consent=False)
    assert not en_blk["ok"] and en_blk["status"] == "CONSENT_REQUIRED"
    en_ok = enroll_speaker("spk_tarik", "Tarik", consent=True)
    assert en_ok["ok"]

    st = get_perception_status()
    assert st["ok"] and any(m["id"] == "opencv" and m["installed"] for m in st["models"])
    assert emergency_perception_stop()["controls"]["mic_enabled"] is False
    assert purge_perception_history()["ok"]


def test_perception_apis_and_e2e():
    srv = DashboardServer()
    client = TestClient(srv._build_app())
    assert client.get("/api/perception/status").status_code == 401

    tok = "perc-e2e-tok"
    srv._tokens[tok] = time.time()
    hdrs = {"Authorization": f"Bearer {tok}"}

    assert client.get("/api/perception/status", headers=hdrs).status_code == 200
    assert client.post("/api/perception/camera/capture", headers=hdrs).status_code == 403
    assert client.post("/api/perception/speaker/enroll", json={"speaker_id": "s1", "display_name": "Guest", "consent": False}, headers=hdrs).status_code == 403

    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = int(s.getsockname()[1])
    server = uvicorn.Server(uvicorn.Config(srv._build_app(), host="127.0.0.1", port=port, log_level="warning"))
    threading.Thread(target=server.run, daemon=True).start()
    time.sleep(1.2)

    errors: list[str] = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1280, "height": 800})
        page.on("pageerror", lambda exc: errors.append(f"PAGEERROR: {exc}"))
        page.on("console", lambda msg: errors.append(f"CONSOLE_ERR: {msg.text}") if msg.type == "error" else None)

        page.goto(f"http://127.0.0.1:{port}/os/", wait_until="networkidle")
        page.evaluate(f"sessionStorage.setItem('jarvis_token', '{tok}')")
        page.reload(wait_until="networkidle")

        page.get_by_role("button", name="Perception", exact=True).click()
        page.get_by_text("AYAT PERCEPTION & AWARENESS", exact=True).wait_for(state="visible", timeout=3000)
        page.get_by_role("button", name="Enable Camera", exact=True).click()
        page.get_by_role("button", name="Stop Sensors", exact=True).click()
        page.get_by_role("button", name="Model Manager", exact=True).click()
        page.get_by_role("button", name="Privacy & Retention", exact=True).click()
        page.get_by_role("button", name="Purge Stored Events", exact=True).click()
        page.wait_for_timeout(200)
        browser.close()

    server.should_exit = True
    assert not errors, f"Browser errors: {errors}"


if __name__ == "__main__":
    test_perception_units()
    print("PASS  test_perception_units")
    test_perception_apis_and_e2e()
    print("PASS  test_perception_apis_and_e2e (0 console/page errors)")
    print("\nALL PERCEPTION ENGINE TESTS PASSED")

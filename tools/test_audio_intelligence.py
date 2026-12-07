"""tools/test_audio_intelligence.py — Smart Audio Intelligence Test Suite."""
from __future__ import annotations

import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import numpy as np
from core.audio_intelligence import (
    AUDIO_PROFILES,
    discover_audio_devices,
    score_signal,
    select_best_devices,
)


def test_real_device_discovery():
    disc = discover_audio_devices()
    assert disc["ok"] is True
    assert disc["input_count"] if "input_count" in disc else len(disc["inputs"]) >= 1
    assert len(disc["outputs"]) >= 1


def test_signal_scoring_and_clipping_detection():
    # Clean speech-like sine wave
    t = np.linspace(0, 0.25, 12000, endpoint=False)
    clean = 0.25 * np.sin(2 * np.pi * 220 * t)
    s_clean = score_signal(clean)
    assert s_clean["ok"] and s_clean["status"] == "HEALTHY" and s_clean["score"] > 60.0

    # Clipping signal
    clipped = np.clip(clean * 10.0, -1.0, 1.0)
    s_clip = score_signal(clipped)
    assert s_clip["status"] == "CLIPPING" and s_clip["score"] < s_clean["score"]

    # Silent mic
    s_quiet = score_signal(np.zeros(4000))
    assert s_quiet["status"] == "QUIET"


def test_fallback_and_profiles():
    assert len(AUDIO_PROFILES) == 5
    sel = select_best_devices(saved_input="NonExistentMicXYZ", saved_output="NonExistentSpeakerXYZ")
    assert sel["ok"] and sel["status"] == "FALLBACK_USED"
    assert sel["input"] is not None and sel["output"] is not None


def test_audio_api_endpoint():
    from starlette.testclient import TestClient
    from dashboard.server import DashboardServer

    srv = DashboardServer()
    tok = "audio-test-tok"
    srv._tokens[tok] = time.time()
    client = TestClient(srv._build_app())

    assert client.get("/api/audio/status").status_code == 401
    r = client.get("/api/audio/status", headers={"Authorization": f"Bearer {tok}"})
    assert r.status_code == 200
    data = r.json()
    assert data["ok"] and len(data["profiles"]) == 5


if __name__ == "__main__":
    for fn in (test_real_device_discovery, test_signal_scoring_and_clipping_detection, test_fallback_and_profiles, test_audio_api_endpoint):
        fn()
        print(f"PASS  {fn.__name__}")
    print("\nALL 4/4 AUDIO INTELLIGENCE TESTS PASSED")

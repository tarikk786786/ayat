"""tools/test_music_studio.py — End-to-End Verification for AYAT Music Studio & Local Voice Stack."""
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

from core.music_studio import (
    add_favorite,
    get_music_status,
    list_favorites,
    parse_music_voice_command,
    scan_local_library,
)
from core.voice_router import EXCLUDED_VOICE_MODELS, get_local_voice_stack_status
from dashboard.server import DashboardServer


def test_music_studio_units():
    st = get_music_status()
    assert st["ok"] and "qt_multimedia" in st["engines"]
    assert len(st["providers"]) >= 10
    assert isinstance(scan_local_library(), list)

    fav_res = add_favorite({
        "track_id": "test:sufi-01",
        "title": "Kun Faya Kun (Test)",
        "artist": "A.R. Rahman",
        "source": "local",
        "stream_url": "",
        "language": "Urdu/Hindi",
    })
    assert fav_res["ok"]
    assert any(f["track_id"] == "test:sufi-01" for f in list_favorites())

    cmd_bass = parse_music_voice_command("Lower the bass")
    assert cmd_bass["action"] == "eq_lower_bass"
    assert cmd_bass["state"]["state"]["eq_bands"]["60Hz"] < 1.5

    cmd_fav = parse_music_voice_command("AYAT, play my favourite music.")
    assert cmd_fav["action"] == "play_favorites"

    cmd_vis = parse_music_voice_command("Show beautiful music visuals.")
    assert cmd_vis["action"] == "open_visualizer"

    cmd_tr = parse_music_voice_command("Continue on my phone.")
    assert cmd_tr["action"] == "transfer_playback"


def test_voice_stack_and_music_apis():
    vstack = get_local_voice_stack_status()
    assert vstack["primary_tts"]["hindi"] == "Divya"
    assert vstack["primary_tts"]["urdu"] == "Zainab"
    excluded_ids = {m["id"] for m in EXCLUDED_VOICE_MODELS}
    assert "bodhan-ai/indic-speak" in excluded_ids
    assert "bodhan-ai/indic-transcribe-flex" in excluded_ids

    srv = DashboardServer()
    client = TestClient(srv._build_app())
    assert client.get("/api/music/status").status_code == 401
    assert client.get("/api/voice/stack").status_code == 401

    tok = "music-e2e-tok"
    srv._tokens[tok] = time.time()
    hdrs = {"Authorization": f"Bearer {tok}"}

    assert client.get("/api/music/status", headers=hdrs).status_code == 200
    assert client.get("/api/music/favorites", headers=hdrs).status_code == 200
    assert client.get("/api/voice/stack", headers=hdrs).status_code == 200

    rc = client.post("/api/music/command", json={"text": "Pause when I need to talk."}, headers=hdrs)
    assert rc.status_code == 200
    assert rc.json()["action"] == "duck_or_pause"


def test_playwright_music_studio():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = int(s.getsockname()[1])

    srv = DashboardServer()
    tok = "e2e-music-tok"
    srv._tokens[tok] = time.time()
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

        page.get_by_role("button", name="Music Studio", exact=True).click()
        page.get_by_text("AYAT MUSIC STUDIO", exact=True).wait_for(state="visible", timeout=3000)

        page.get_by_label("Music Voice Command").fill("Lower the bass")
        page.get_by_role("button", name="Ask AYAT", exact=True).click()
        page.get_by_text("Lowered 60Hz and 230Hz bass bands.", exact=True).wait_for(state="visible", timeout=3000)

        for tab in ("Radio Browser", "Discovery & Mixes", "Favorites & Stack", "Player & EQ"):
            page.get_by_role("button", name=tab, exact=True).click()
            page.wait_for_timeout(150)

        browser.close()

    server.should_exit = True
    assert not errors, f"Browser errors: {errors}"


if __name__ == "__main__":
    test_music_studio_units()
    print("PASS  test_music_studio_units")
    test_voice_stack_and_music_apis()
    print("PASS  test_voice_stack_and_music_apis")
    test_playwright_music_studio()
    print("PASS  test_playwright_music_studio (0 console/page errors)")
    print("\nALL MUSIC STUDIO TESTS PASSED")

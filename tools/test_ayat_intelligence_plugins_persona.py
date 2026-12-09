"""tools/test_ayat_intelligence_plugins_persona.py — Acceptance Tests for:
1. AYAT Female Girlfriend Persona Lock, Feminine Grammar & Female Voice Lock
2. Plugin Center (11 pages, 8 Add Plugin flows, shared tool registry, Playwright E2E in /os/ & /command-center/)
3. Self-Improving Intelligence Engine, Progressive Skills & Specialist Workers
"""
from __future__ import annotations

import json
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import uvicorn
from playwright.sync_api import sync_playwright
from starlette.testclient import TestClient

from core.persona import AYAT_PERSONA, EMOTIONAL_SPEECH_PROFILES, enforce_feminine_hindi_grammar, validate_persona_response
from dashboard.server import DashboardServer


def test_persona_and_voice_lock():
    assert AYAT_PERSONA["identity"] == "female"
    assert AYAT_PERSONA["relationship"] == "AI girlfriend"
    assert AYAT_PERSONA["address_user_as"] == "Tarik"
    assert AYAT_PERSONA["forbidden_address"] == "Boss"
    assert AYAT_PERSONA["masculine_voice_fallback"] == "forbidden"
    assert len(EMOTIONAL_SPEECH_PROFILES) == 17

    # Grammar safeguard & validator
    slipped = "Main samajh gaya Boss, main check kar raha hoon."
    assert not validate_persona_response(slipped)["ok"]
    fixed = enforce_feminine_hindi_grammar(slipped)
    assert validate_persona_response(fixed)["ok"], f"Still invalid: {fixed}"
    assert "Tarik" in fixed and "Boss" not in fixed

    # Conversation engine across 6 test prompts
    srv = DashboardServer()
    client = TestClient(srv._build_app())
    tok = "persona-test-tok"
    srv._tokens[tok] = time.time()
    headers = {"Authorization": f"Bearer {tok}"}

    prompts = [
        "Tum kya kar rahi ho?",
        "Meri baat sun rahi ho?",
        "Can you help me?",
        "Mujhe coding mein help chahiye.",
        "I am feeling sad.",
        "Good morning.",
    ]
    for p in prompts:
        r = client.post("/api/chat", headers=headers, json={"message": p, "conversation_id": "persona_suite"})
        assert r.status_code == 200
        d = r.json()
        assert d["persona"]["identity"] == "female"
        assert d["persona"]["validation"]["ok"] is True, f"Failed persona check for '{p}': {d['reply']}"

    # Voice synthesis female lock test
    v = client.post("/api/voice/synthesize", headers=headers, json={"text": "Haan Tarik, main sun rahi hoon.", "emotion": "loving"})
    assert v.status_code == 200
    vd = v.json()
    if vd.get("status") == "NO_TTS_ENGINE":
        # Honest fallback on hosts without hi-IN/ur-IN female SAPI, Edge TTS, or VEXYL
        assert vd.get("route", {}).get("supported_spoken_language") is True
    else:
        assert vd["ok"] is True
        assert vd.get("voice_gender") == "female" or "Divya" in str(vd.get("speaker", ""))
    print("PASS  test_persona_and_voice_lock")


def test_plugin_center_and_intelligence_apis():
    srv = DashboardServer()
    client = TestClient(srv._build_app())
    tok = "plugin-intel-tok"
    srv._tokens[tok] = time.time()
    headers = {"Authorization": f"Bearer {tok}"}

    # 1. Install OpenAPI plugin -> dynamically registers tools
    spec = {
        "openapi": "3.0.0",
        "info": {"title": "WeatherTest", "description": "Test OpenAPI Weather"},
        "paths": {"/forecast": {"get": {"operationId": "get_forecast", "summary": "Get weather forecast"}}},
    }
    r = client.post("/api/plugins/install", headers=headers, json={"kind": "openapi_spec", "spec_json": json.dumps(spec)})
    assert r.status_code == 200 and r.json()["ok"] is True
    pid = r.json()["id"]

    # Tool appears in shared dynamic tool registry
    ts = client.get("/api/tools/search?q=forecast", headers=headers)
    assert ts.status_code == 200 and any("forecast" in t["name"] for t in ts.json()["tools"])

    # Test connection, toggle, credentials, permissions, logs, uninstall
    assert client.post(f"/api/plugins/{pid}/test", headers=headers).status_code == 200
    assert client.post(f"/api/plugins/{pid}/toggle", headers=headers, json={"enabled": False}).json()["enabled"] is False
    assert client.post(f"/api/plugins/{pid}/toggle", headers=headers, json={"enabled": True}).json()["enabled"] is True
    assert client.post(f"/api/plugins/{pid}/credentials", headers=headers, json={"credentials": {"API_KEY": "secret123"}}).json()["ok"] is True
    assert client.post(f"/api/plugins/{pid}/permissions", headers=headers, json={"permissions": ["read", "network.http"]}).json()["ok"] is True
    assert len(client.get(f"/api/plugins/logs?plugin_id={pid}", headers=headers).json()["logs"]) >= 4

    # Uninstall revokes tools
    assert client.delete(f"/api/plugins/{pid}", headers=headers).json()["ok"] is True
    ts2 = client.get("/api/tools/search?q=weathertest_get_forecast", headers=headers)
    assert not any(t["name"] == "weathertest_get_forecast" for t in ts2.json()["tools"])

    # 2. Intelligence Engine: Smart Planning & Self-Learning Skill Draft -> Promote
    plan = client.post("/api/intelligence/plan", headers=headers, json={"task": "Check system CPU and memory telemetry"})
    assert plan.status_code == 200 and plan.json()["persona_enforced"] is True

    draft = client.post(
        "/api/intelligence/learn",
        headers=headers,
        json={
            "name": "System Health Routine",
            "purpose": "Check system telemetry and summarize for Tarik",
            "triggers": ["health", "telemetry"],
            "steps": ["Call system_telemetry", "Summarize in AYAT feminine voice"],
            "tools": ["system_telemetry"],
        },
    )
    assert draft.status_code == 200 and draft.json()["ok"] is True
    did = draft.json()["id"]
    promo = client.post(f"/api/intelligence/drafts/{did}/promote", headers=headers)
    assert promo.status_code == 200 and promo.json()["ok"] is True
    ev = client.get("/api/intelligence/eval", headers=headers)
    assert ev.status_code == 200 and len(ev.json()["workers"]) == 11
    print("PASS  test_plugin_center_and_intelligence_apis")


def test_playwright_plugin_center_in_both_uis():
    srv = DashboardServer()
    app = srv._build_app()
    port = 18941
    config = uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning")
    server = uvicorn.Server(config)
    th = threading.Thread(target=server.run, daemon=True)
    th.start()
    time.sleep(1.0)

    errors: list[str] = []
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            ctx = browser.new_context(viewport={"width": 1360, "height": 840})
            page = ctx.new_page()
            page.on("pageerror", lambda err: errors.append(f"pageerror: {err}"))
            page.on("console", lambda msg: errors.append(f"console.{msg.type}: {msg.text}") if msg.type == "error" else None)

            tok = "pw-plugin-tok"
            srv._tokens[tok] = time.time()
            page.add_init_script(f"sessionStorage.setItem('ayat_token', '{tok}');")

            # 1. Verify PLUGINS & INTEGRATIONS in AYAT Web OS (/os/)
            page.goto(f"http://127.0.0.1:{port}/os/", wait_until="networkidle")
            page.get_by_role("button", name="PLUGINS & INTEGRATIONS").click()
            page.wait_for_timeout(200)
            assert page.get_by_role("button", name="Add Plugin").is_visible()

            # 2. Verify PLUGINS & INTEGRATIONS + Intelligence Brain in AYAT Command Center (/command-center/)
            page.goto(f"http://127.0.0.1:{port}/command-center/", wait_until="networkidle")
            page.get_by_role("button", name="PLUGINS & INTEGRATIONS", exact=True).first.click()
            page.wait_for_timeout(200)
            assert page.get_by_role("button", name="Add Plugin").is_visible()
            page.get_by_role("button", name="Intelligence Brain", exact=True).click()
            page.wait_for_timeout(200)

            browser.close()
    finally:
        server.should_exit = True

    assert not errors, f"Playwright errors: {errors}"
    print("PASS  test_playwright_plugin_center_in_both_uis (0 console/page errors)")


if __name__ == "__main__":
    test_persona_and_voice_lock()
    test_plugin_center_and_intelligence_apis()
    test_playwright_plugin_center_in_both_uis()
    print("\nALL INTELLIGENCE, PLUGIN CENTER & PERSONA TESTS PASSED")

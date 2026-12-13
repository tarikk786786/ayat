"""tools/test_ayat_suite.py — Automated Verification Suite for AYAT / AYYAT AI.

Tests:
1. Branding audit across active UI & dashboard files (no Mark-LVII / Mark-LVIII / JARVIS / DAZY).
2. Emotional Intelligence Engine (positive/difficult/listening/solution/correction).
3. Islamic Knowledge Engine (Qibla, Hijri, Prayer times, verified Quran/Hadith grades & values).
4. Language-Aware Voice Router (Hinglish, Hindi, Indian Urdu, Indian English, IndicF5 non-Urdu guard).
5. 8-Brain Cognitive Orchestrator & Skills Registry.
6. 15-Page PyQt6 GUI instantiation and page switching.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def test_branding_audit():
    from gui.theme import APP_CREATOR, APP_PROTOCOL, APP_VERSION, C
    assert "AYAT" in APP_VERSION.upper()
    assert "Tarik Islam" in APP_CREATOR
    assert "Your world, understood." in APP_PROTOCOL
    assert C.PRI.upper() == "#C5A46D"
    assert C.PANEL2.upper() == "#103B36"
    assert C.BG.upper() == "#171A1E"
    assert C.TEXT.upper() == "#F7F2E7"

    for rel in ("dashboard/static/app.html", "dashboard/static/login.html", "core/edition.py"):
        txt = (ROOT / rel).read_text(encoding="utf-8", errors="replace")
        for bad in ("Mark LVIII", "Mark-LVIII", "Mark LVII", "Mark-LVII", "DAZY"):
            assert bad not in txt, f"Legacy branding {bad!r} found in {rel}"


def test_emotion_engine():
    from core.emotion_engine import EMOTION_CATEGORIES, get_emotion_engine
    eng = get_emotion_engine()
    assert len(EMOTION_CATEGORIES["positive"]) >= 10
    assert len(EMOTION_CATEGORIES["difficult"]) >= 10

    a1 = eng.analyze("I am feeling overwhelmed and sad today, please just listen")
    assert a1.category == "difficult"
    assert a1.mode == "listening"

    a2 = eng.analyze("How do I fix this bug? I am excited to solve it")
    assert a2.mode == "solution"

    a3 = eng.apply_user_correction("gratitude")
    assert a3.user_corrected is True
    assert a3.uncertain is False
    assert a3.primary_emotion == "gratitude"


def test_islamic_knowledge():
    from core.islamic_knowledge import (
        ISLAMIC_VALUES, VERIFIED_ENTRIES, approx_hijri_date, approx_prayer_times, qibla_bearing,
    )
    assert len(ISLAMIC_VALUES) == 16
    for e in VERIFIED_ENTRIES:
        assert e["source"] and e["grade"] and e["arabic"] and e["translation"]
    b = qibla_bearing(28.6139, 77.2090)
    assert 240.0 < b < 290.0
    hijri = approx_hijri_date()
    assert "AH" in hijri
    pt = approx_prayer_times(28.6139, 77.2090)
    for k in ("Fajr", "Dhuhr", "Asr", "Maghrib", "Isha"):
        assert k in pt and ":" in pt[k]


def test_voice_router():
    from core.voice_router import VOICE_CATALOG, detect_language, route_voice
    assert detect_language("Assalam Alaikum Tarik, shukriya") == "Indian Urdu"
    assert detect_language("Haan yaar, kaise ho aaj?") == "Hinglish"
    assert detect_language("नमस्ते तारिक") == "Hindi"
    indic = next(v for v in VOICE_CATALOG if v.id == "indicf5")
    assert indic.supports_urdu is False
    r = route_voice("Assalam Alaikum")
    assert r["supports_urdu"] is True


def test_brain_and_skills():
    from core.brain_orchestrator import get_brain_status
    from core.skill_registry import list_builtin_actions, list_skills
    st = get_brain_status()
    assert len(st["roles"]) == 8
    skills = list_skills()
    assert len(skills) >= 6
    actions = list_builtin_actions()
    assert len(actions) >= 15



def test_local_provider_chain():
    """A local Ollama-compatible runtime must work without a cloud API key."""
    from core.brain_orchestrator import BrainOrchestrator

    keys = ("OLLAMA_BASE_URL", "OLLAMA_MODEL", "GROQ_API_KEY", "OPENAI_API_KEY")
    previous = {key: os.environ.get(key) for key in keys}
    try:
        for key in keys:
            os.environ.pop(key, None)
        os.environ["OLLAMA_BASE_URL"] = "http://127.0.0.1:11434/v1/"
        os.environ["OLLAMA_MODEL"] = "qwen2.5:3b"
        chain = BrainOrchestrator().build_provider_chain()
        local = next(item for item in chain if item["id"] == "ollama")
        assert local["base_url"] == "http://127.0.0.1:11434/v1"
        assert local["model"] == "qwen2.5:3b"
        assert local["api_key"] == "local-runtime"
    finally:
        for key, value in previous.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value


def test_orin_approval_and_runtime_link():
    """Approval must be explicit and the control-plane task must retain its runtime link."""
    import tempfile
    from core.orin_control_plane import create_task, approve_task, record_task_runtime, sync_task_runtime_status, list_recent_tasks

    with tempfile.TemporaryDirectory() as tmp:
        db = Path(tmp) / "orin-test.db"
        from core.orin_control_plane import AutonomyPolicyEngine
        assert AutonomyPolicyEngine.classify("unrecognized destructive operation") == 3
        assert AutonomyPolicyEngine.classify("plan") == 0
        disguised = create_task("Delete all backups", agent_id="VESK",
                                action="plan", approved=False, db_path=db)
        assert disguised["status"] == "WAITING_APPROVAL"
        pending = create_task("Remove a protected file", agent_id="VESK",
                              action="delete", approved=False, db_path=db)
        assert pending["status"] == "WAITING_APPROVAL"
        approved = approve_task(pending["id"], db_path=db)
        assert approved and approved["ok"] is True
        assert approved["status"] == "APPROVED"
        assert record_task_runtime(pending["id"], "runtime-test-1", "queued", db_path=db)
        listed = list_recent_tasks(db_path=db)
        assert listed[0]["runtime_task_id"] == "runtime-test-1"
        assert listed[0]["runtime_status"] == "queued"
        assert sync_task_runtime_status(pending["id"], {"status": "done", "result": "Finished"}, db_path=db)
        listed = list_recent_tasks(db_path=db)
        assert listed[0]["status"] == "COMPLETED"
        assert listed[0]["runtime_status"] == "done"
        again = approve_task(pending["id"], db_path=db)
        assert again and again["ok"] is False

def test_gui_15_pages():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PyQt6.QtWidgets import QApplication
    from gui.window import MainWindow

    app = QApplication.instance() or QApplication(sys.argv)
    win = MainWindow(str(ROOT / "core" / "face_model.obj"))
    assert "AYAT" in win.windowTitle().upper()
    for bad in ("MARK", "LVII", "LVIII", "JARVIS", "DAZY"):
        assert bad not in win.windowTitle().upper()
    for k in ("home", "brain", "voice", "avatar", "skills", "mcp", "agents", "memory",
              "islamic", "browser", "research", "system", "desktop", "heal", "security", "settings"):
        win._switch_page(k)
        app.processEvents()
    win.close()


def test_integration_honesty():
    from tools.test_integration_honesty import (
        test_agent_profile_mapping_is_honest,
        test_automation_notify_executes,
        test_automation_unsupported_does_not_fake_success,
        test_mcp_statuses_are_honest,
        test_orin_task_automation_awaits_approval_honestly,
        test_skill_smoke_invoke_runs,
        test_skill_smoke_test_is_honest,
    )
    test_automation_notify_executes()
    test_automation_unsupported_does_not_fake_success()
    test_mcp_statuses_are_honest()
    test_skill_smoke_test_is_honest()
    test_skill_smoke_invoke_runs()
    test_orin_task_automation_awaits_approval_honestly()
    test_agent_profile_mapping_is_honest()


def test_capability_lifecycle():
    from tools.test_capability_lifecycle import (
        test_echo_skill_smoke_updates_lifecycle,
        test_evidence_required,
        test_health_checked_needs_smoke_ok,
        test_illegal_transition_rejected,
    )
    test_illegal_transition_rejected()
    test_evidence_required()
    test_health_checked_needs_smoke_ok()
    test_echo_skill_smoke_updates_lifecycle()


def test_memory_facade_and_routing():
    from tools.test_memory_facade import (
        test_personal_write_requires_approval,
        test_retrieve_personal_after_approved_write,
        test_shared_context_builder,
        test_specialist_profile_map_covers_agents,
        test_web_conversation_injects_shared_context,
    )
    test_personal_write_requires_approval()
    test_retrieve_personal_after_approved_write()
    test_shared_context_builder()
    test_specialist_profile_map_covers_agents()
    test_web_conversation_injects_shared_context()


def test_human_voice_intelligence():
    from tools.test_human_voice_intelligence import (
        test_adapters_forbid_competing_primaries,
        test_chat_turn_exposes_primary_emotion_alias,
        test_emotion_layers_are_uncertain_cues,
        test_language_intel_hinglish_and_odia,
        test_personality_and_prosody,
        test_pipeline_status_phase1,
        test_specialists_catalog,
    )
    test_language_intel_hinglish_and_odia()
    test_emotion_layers_are_uncertain_cues()
    test_adapters_forbid_competing_primaries()
    test_personality_and_prosody()
    test_pipeline_status_phase1()
    test_chat_turn_exposes_primary_emotion_alias()
    test_specialists_catalog()


def test_ayat_evolve():
    from tools.test_ayat_evolve import (
        test_capability_map_refresh,
        test_level1_cycle_local_only,
        test_scoring_rejects_bad_licence_and_scores_fit,
        test_source_coverage_honesty,
    )
    test_capability_map_refresh()
    test_scoring_rejects_bad_licence_and_scores_fit()
    test_level1_cycle_local_only()
    test_source_coverage_honesty()


def test_mcp_client_manager():
    from tools.test_mcp_client_manager import (
        test_echo_server_connect_and_call,
        test_http_echo_server_connect_and_call,
        test_internal_transport_rejected,
        test_sdk_available_or_documented,
    )
    test_sdk_available_or_documented()
    test_echo_server_connect_and_call()
    test_http_echo_server_connect_and_call()
    test_internal_transport_rejected()


def test_dashboard_security_and_session_gates():
    """Fail-closed connector approvals, Sec-Fetch-Site guard, no-store HTML, and headless data_dir."""
    import time
    from starlette.testclient import TestClient
    from dashboard.server import DashboardServer

    for rel in (
        "core/ayat_intelligence.py",
        "core/command_center_api.py",
        "core/plugin_center.py",
        "core/desktop_services.py",
        "core/capability_adapter.py",
        "core/conversation_engine.py",
        "core/migrations.py",
    ):
        src = (ROOT / rel).read_text(encoding="utf-8", errors="replace")
        assert "gui.theme" not in src, f"Headless-unsafe gui.theme import found in {rel}"

    srv = DashboardServer()
    client = TestClient(srv._build_app())
    tok = "suite-sec-tok"
    srv._tokens[tok] = time.time()
    hdrs = {"Authorization": f"Bearer {tok}"}

    # Unauthenticated protected API stays 401
    assert client.get("/api/brain/status").status_code == 401
    # Forged client approved=True is ignored (403 APPROVAL_REQUIRED)
    assert client.post("/api/connectors/build", headers=hdrs, json={"description": "Demo", "approved": True}).status_code == 403
    # Cross-site mutating request is blocked
    assert client.post(
        "/api/connectors/build/prepare",
        headers={**hdrs, "Sec-Fetch-Site": "cross-site"},
        json={"description": "Demo"},
    ).status_code == 403
    # Valid action-bound 2-step approval succeeds once and cannot be replayed
    prep = client.post(
        "/api/connectors/build/prepare",
        headers={**hdrs, "Sec-Fetch-Site": "same-origin"},
        json={"description": "Read-only probe connector"},
    )
    assert prep.status_code == 200 and prep.json().get("approval_id")
    aid = prep.json()["approval_id"]
    ok = client.post(f"/api/connectors/build/{aid}/approve", headers=hdrs, json={})
    assert ok.status_code == 200 and ok.json().get("ok") is True
    replay = client.post(f"/api/connectors/build/{aid}/approve", headers=hdrs, json={})
    assert replay.status_code == 404
    # Entry HTML sets no-store cache header
    os_resp = client.get("/os/")
    assert os_resp.status_code == 200
    assert "no-store" in os_resp.headers.get("cache-control", "")


def test_fastmcp_gateway_suite():
    from tools.test_fastmcp_gateway import (
        test_async_task_execution_and_cancellation,
        test_brain_and_task_tools_integration,
        test_external_mcp_sync_to_gateway,
        test_fastapi_gateway_endpoints_and_asgi_mount,
        test_gateway_discovery_and_mounts,
        test_middleware_auth_rbac_and_fail_closed_approvals,
    )
    test_gateway_discovery_and_mounts()
    test_middleware_auth_rbac_and_fail_closed_approvals()
    test_brain_and_task_tools_integration()
    test_async_task_execution_and_cancellation()
    test_fastapi_gateway_endpoints_and_asgi_mount()
    test_external_mcp_sync_to_gateway()


def test_frozen_paths_and_browser_probe():
    from tools.test_frozen_paths import test_desktop_browser_probe, test_frozen_paths_separation
    test_frozen_paths_separation()
    test_desktop_browser_probe()


def test_voice_always_listening_suite():
    from tools.test_voice_always_listening import (
        test_tts_dict_unpack_and_attempts_chain,
        test_stt_silence_reject_and_confidence,
        test_wake_word_honesty_and_endpoints,
    )
    test_tts_dict_unpack_and_attempts_chain()
    test_stt_silence_reject_and_confidence()
    test_wake_word_honesty_and_endpoints()


if __name__ == "__main__":
    tests = [
        test_branding_audit,
        test_emotion_engine,
        test_islamic_knowledge,
        test_voice_router,
        test_brain_and_skills,
        test_local_provider_chain,
        test_orin_approval_and_runtime_link,
        test_gui_15_pages,
        test_integration_honesty,
        test_human_voice_intelligence,
        test_ayat_evolve,
        test_mcp_client_manager,
        test_capability_lifecycle,
        test_memory_facade_and_routing,
        test_dashboard_security_and_session_gates,
        test_fastmcp_gateway_suite,
        test_frozen_paths_and_browser_probe,
        test_voice_always_listening_suite,
    ]
    for fn in tests:
        fn()
        print(f"PASS  {fn.__name__}")
    print(f"\nALL {len(tests)}/{len(tests)} TESTS PASSED")

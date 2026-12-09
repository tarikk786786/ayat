"""Unit gates for AYAT Human Voice Intelligence Phase 1."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def test_language_intel_hinglish_and_urdu():
    from core.human_voice.language_intel import analyze_language

    hi = analyze_language("Haan yaar, bahut tired hoon aaj")
    assert hi["language"] in ("Hinglish", "Odia-Hinglish")
    assert hi["method"] == "heuristic"

    ur = analyze_language("السلام علیکم، آپ کیسے ہیں؟ شکریہ")
    assert ur["script"] == "Arabic-Urdu"
    assert ur["language"] == "Indian Urdu"


def test_emotion_layers_are_uncertain_cues():
    from core.human_voice.emotion_layers import analyze_emotion_layers

    emo = analyze_emotion_layers("I am feeling overwhelmed and sad today, please just listen")
    assert emo["primary_emotion"] in ("sadness", "overwhelm", "stress", "loneliness")
    assert emo["intention"] == "be_heard"
    assert emo["uncertain"] is True or emo["confidence"] < 0.95
    assert "not a claim" in (emo.get("honesty") or "").lower()
    assert emo.get("emotion") == emo["primary_emotion"]


def test_adapters_forbid_competing_primaries():
    from core.human_voice.adapters import adapter_summary

    summary = adapter_summary()
    assert "adapters" in summary
    sense = next(a for a in summary["adapters"] if a["id"] == "sensevoice")
    assert sense["status"] == "deferred"
    assert "NOT Hindi" in sense["notes"] or "not" in sense["notes"].lower()
    assert any("Pipecat" in f or "pipecat" in f.lower() for f in summary["forbidden"])


def test_personality_and_prosody():
    from core.human_voice.personality import PROFILES, get_active_personality
    from core.human_voice.prosody import resolve_prosody

    assert "caring" in PROFILES
    p = get_active_personality()
    assert p.id in PROFILES
    pros = resolve_prosody(expression_style="warm_sweet_affectionate", speed=1.1)
    assert pros["prosody_key"] == "affectionate"
    assert pros["controls"]["pace"] > 0


def test_pipeline_status_phase1():
    from core.human_voice import list_capability_map, system_status

    status = system_status()
    assert status["ok"] is True
    assert status["phase"] == 1
    assert status["system"].startswith("AYAT Human Voice")
    caps = list_capability_map()
    assert "listening" in caps and "deferred" in caps
    assert caps["supported_spoken_languages"] == ["Hinglish", "Urdu"]
    assert "diarization" in caps["deferred"]


def test_specialists_catalog():
    from core.human_voice.specialists import list_specialists
    from core.wake_word import active_wake_model, wake_phrase_label
    from core.human_voice.vad_silero import is_speech, status as vad_status
    import numpy as np

    specs = {s["id"]: s for s in list_specialists()}
    for required in ("silero_vad", "deepfilternet", "openwakeword", "pyannote_audio", "whisperlivekit"):
        assert required in specs, required
        assert specs[required]["github"].startswith("https://github.com/")
        assert specs[required]["role"]
    assert "Ayat" in wake_phrase_label()
    assert active_wake_model()
    st = vad_status()
    assert "installed" in st
    # Energy fallback must work without torch.
    out = is_speech(np.zeros(512, dtype=np.float32), sample_rate=16000)
    assert out["ok"] is True
    assert out["backend"] in ("silero", "energy_fallback", "empty")


def test_chat_turn_exposes_primary_emotion_alias():
    from core.conversation_engine import chat_turn

    result = chat_turn("Assalamu Alaikum Tarik, shukriya", conversation_id="hvi_test")
    assert result["ok"] is True
    emo = result["emotion"]
    assert emo.get("primary_emotion")
    assert emo.get("emotion") == emo.get("primary_emotion")
    assert "language_intel" in result


if __name__ == "__main__":
    for fn in (
        test_language_intel_hinglish_and_urdu,
        test_emotion_layers_are_uncertain_cues,
        test_adapters_forbid_competing_primaries,
        test_personality_and_prosody,
        test_pipeline_status_phase1,
        test_chat_turn_exposes_primary_emotion_alias,
        test_specialists_catalog,
    ):
        fn()
        print(f"PASS  {fn.__name__}")
    print("\nALL HUMAN VOICE INTELLIGENCE TESTS PASSED")

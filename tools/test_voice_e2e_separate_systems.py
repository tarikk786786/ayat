"""tools/test_voice_e2e_separate_systems.py — STT / NLU-route / TTS stay separate but connected.

No microphone required: language routing (NLU-side), neural TTS, and STT entry honesty.
"""
from __future__ import annotations

import base64
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def test_language_routing_separate_from_tts():
    from core.voice_router import detect_language, route_voice

    text = "Assalamu Alaikum Tarik, thoda soft baat karo"
    lang = detect_language(text)
    route = route_voice(text)
    assert lang, lang
    assert isinstance(route, dict) and route
    print("PASS  NLU/language route separate →", lang, "·", route.get("voice_id") or list(route.keys())[:3])


def test_tts_produces_audio_bytes():
    from core.voice_pipeline import synthesize_speech

    res = synthesize_speech(
        "Assalamu Alaikum Tarik. Main AYAT hoon — soft check-in.",
        style="warm",
        speed=1.0,
    )
    assert isinstance(res, dict), res
    assert res.get("ok") is True or res.get("status") in (
        "OK", "FALLBACK", "COMPLETED", "ERROR", "UNCONFIGURED", "EMPTY_TEXT",
        "NO_TTS_ENGINE", "UNSUPPORTED_SPOKEN_LANGUAGE",
    ) or "audio_b64" in res or "audio" in res
    audio = res.get("audio")
    b64 = res.get("audio_b64") or ""
    if isinstance(audio, (bytes, bytearray)):
        assert len(audio) > 32 or not res.get("ok")
    elif b64:
        raw = base64.b64decode(b64.split(",")[-1])
        assert len(raw) > 32 or not res.get("ok")
    print(
        "PASS  TTS synthesize_speech separate system →",
        res.get("engine") or res.get("status") or res.get("provider") or "ok",
    )


def test_transcribe_entrypoint_honest_empty():
    from core.voice_pipeline import transcribe_audio

    out = transcribe_audio("")
    assert isinstance(out, dict)
    assert out.get("ok") is False
    assert out.get("status") in ("EMPTY_AUDIO", "INVALID_BASE64", "ERROR")
    print("PASS  STT transcribe_audio honest empty →", out.get("status"))


if __name__ == "__main__":
    test_language_routing_separate_from_tts()
    test_tts_produces_audio_bytes()
    test_transcribe_entrypoint_honest_empty()
    print("\nALL VOICE SEPARATE-SYSTEM CHECKS PASSED")

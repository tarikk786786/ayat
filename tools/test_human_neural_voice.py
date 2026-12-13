"""tools/test_human_neural_voice.py — Edge / OpenAI ladder + audio payload honesty."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def test_audio_payload_helper():
    from core.voice_pipeline import _audio_payload

    raw = b"RIFF" + b"\x00" * 40
    b, fmt = _audio_payload(raw, default_format="wav")
    assert b == raw and fmt == "wav"

    b2, fmt2 = _audio_payload({"ok": True, "audio_bytes": raw, "format": "mp3"})
    assert b2 == raw and fmt2 == "mp3"

    b3, _ = _audio_payload({"ok": False, "error": "x"})
    assert b3 is None


def test_edge_provider_available_or_honest():
    from providers.tts_edge import is_available, pick_voice, synthesize

    assert pick_voice("hi-IN") == "hi-IN-SwaraNeural"
    assert pick_voice("en-IN") == "en-IN-NeerjaNeural"
    if not is_available():
        res = synthesize("Assalamu Alaikum Tarik")
        assert res["ok"] is False and res["status"] == "NOT_INSTALLED"
        print("PASS  edge-tts not installed — honest NOT_INSTALLED")
        return

    res = synthesize(
        "Assalamu Alaikum Tarik. Main AYAT hoon.",
        lang_code="hi-IN",
        timeout=40.0,
    )
    assert res.get("ok") is True, res
    assert res.get("format") == "mp3"
    assert isinstance(res.get("audio_bytes"), (bytes, bytearray)) and len(res["audio_bytes"]) > 500
    print(f"PASS  edge-tts → {res['speaker']} ({len(res['audio_bytes'])} bytes)")


def test_pipeline_prefers_neural_over_empty():
    from core.voice_pipeline import synthesize_speech, voice_diagnostics

    diag = voice_diagnostics()
    assert "speak_ladder" in diag
    assert "Edge Neural" in " ".join(diag["speak_ladder"])
    assert diag["stt_engines"]["browser_media_recorder"]["available"] is True

    res = synthesize_speech(
        "Tarik, main AYAT hoon — aapka soft companion voice check.",
        preferred_voice="edge",
        style="warm",
        emotion="affectionate",
    )
    # On CI without network, Edge may fail; accept honest failure OR real audio.
    if res.get("ok"):
        assert res.get("audio_b64")
        assert res.get("format") in ("mp3", "wav", "mpeg")
        assert "SAPI" not in str(res.get("engine", "")) or res.get("fallback")
        print(f"PASS  pipeline speak → {res.get('engine')} / {res.get('speaker')}")
    else:
        assert res.get("error")
        print(f"PASS  pipeline honest failure → {res.get('status')}: {res.get('error')[:120]}")


def test_openai_provider_unconfigured_honest():
    from providers import tts_openai
    # Do not require a key in CI — only assert shape when missing.
    if not tts_openai.is_available():
        res = tts_openai.synthesize("hello")
        assert res["ok"] is False
        assert res["status"] == "UNCONFIGURED"
        print("PASS  openai TTS unconfigured is honest")
    else:
        print("PASS  openai key present (skip force-call)")


if __name__ == "__main__":
    test_audio_payload_helper()
    test_edge_provider_available_or_honest()
    test_pipeline_prefers_neural_over_empty()
    test_openai_provider_unconfigured_honest()
    print("\nALL HUMAN NEURAL VOICE CHECKS PASSED")

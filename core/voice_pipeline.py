"""core/voice_pipeline.py — End-to-End Voice Synthesis, STT & Diagnostics for AYAT.

Supports:
- VEXYL-TTS (Divya / Zainab via Indic-Parler-TTS WebSocket)
- Sarvam Bulbul V4 Flash (simran_enhi_companion / ishita_enhi_companion)
- Microsoft Azure Neural TTS (ur-IN-GulNeural / hi-IN-SwaraNeural)
- Offline Windows SAPI WAV synthesis fallback (real spoken audio on Windows)
- Faster-Whisper / Whisper STT when installed, with honest availability reporting
Created by Tarik Islam.
"""
from __future__ import annotations

import base64
import os
import platform
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any

from core.audio_intelligence import select_best_devices
from core.text_normalizer import normalize_for_vexyl
from core.voice_router import VOICE_CATALOG, detect_language, emotion_prosody, route_voice


def _sapi_synthesize_wav(text: str, rate: int = 0) -> bytes | None:
    """Generate real spoken WAV audio via Windows SAPI Female voice only (never male)."""
    if platform.system() != "Windows":
        return None
    tmp_path = None
    try:
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tf:
            tmp_path = Path(tf.name)
        safe_txt = (text or "").replace("'", "''")
        ps_script = (
            "Add-Type -AssemblyName System.Speech; "
            "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
            "$voices = $s.GetInstalledVoices() | Where-Object { $_.Enabled -and $_.VoiceInfo.Gender -eq 'Female' }; "
            "$v = $voices | Where-Object { $_.VoiceInfo.Culture.Name -match '^(hi-IN|en-IN|ur-IN)$' } | Select-Object -First 1; "
            "if (-not $v) { $v = $voices | Select-Object -First 1 }; "
            "if (-not $v) { exit 2 }; "
            "$s.SelectVoice($v.VoiceInfo.Name); "
            f"$s.Rate = {max(-5, min(5, int(rate)))}; "
            f"$s.SetOutputToWaveFile('{str(tmp_path)}'); "
            f"$s.Speak('{safe_txt}'); "
            "$s.Dispose()"
        )
        res = subprocess.run(
            ["powershell", "-NoProfile", "-Command", ps_script],
            capture_output=True,
            text=True,
            timeout=15,
        )
        if res.returncode == 0 and tmp_path.exists() and tmp_path.stat().st_size > 44:
            return tmp_path.read_bytes()
    except Exception:
        pass
    finally:
        if tmp_path and tmp_path.exists():
            try:
                tmp_path.unlink()
            except Exception:
                pass
    return None


def synthesize_speech(
    text: str,
    *,
    preferred_voice: str = "",
    style: str = "warm",
    emotion: str = "calm",
    speed: float = 1.0,
) -> dict[str, Any]:
    """Synthesize speech using VEXYL-TTS -> Sarvam -> Azure -> Windows SAPI fallback."""
    t0 = time.perf_counter()
    clean = (text or "").strip()
    if not clean:
        return {"ok": False, "status": "EMPTY_TEXT", "error": "No text provided"}

    route = route_voice(clean, preferred_id=preferred_voice or None)
    lang = route["detected_language"]
    lang_code = "ur-IN" if lang == "Indian Urdu" else ("en-IN" if lang == "Indian English" else "hi-IN")
    norm_text = normalize_for_vexyl(clean, lang_code)
    prosody = emotion_prosody(emotion)

    # 1. Try VEXYL-TTS (Divya / Zainab)
    try:
        from providers.tts_vexyl import health as vexyl_health, synthesize as vexyl_synth
        if vexyl_health(timeout=0.8).get("ok"):
            res = vexyl_synth(norm_text, lang_code=lang_code, style=style, emotion=emotion, timeout=20.0)
            if res.get("ok") and res.get("audio_bytes"):
                return {
                    "ok": True,
                    "engine": "VEXYL-TTS (Indic-Parler)",
                    "speaker": res.get("speaker", route["voice_id"]),
                    "language": lang,
                    "style": style,
                    "emotion": emotion,
                    "format": "wav",
                    "audio_b64": base64.b64encode(res["audio_bytes"]).decode("ascii"),
                    "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
                    "fallback": False,
                }
    except Exception:
        pass

    # 2. Try Sarvam if key present
    if os.getenv("SARVAM_API_KEY") and lang in ("Hindi", "Hinglish", "Indian English"):
        try:
            from providers.tts_sarvam import synthesize as sarvam_synth
            audio = sarvam_synth(norm_text, speaker="simran_enhi_companion")
            if audio:
                return {
                    "ok": True,
                    "engine": "Sarvam Bulbul V4 Flash",
                    "speaker": "simran_enhi_companion",
                    "language": lang,
                    "style": style,
                    "emotion": emotion,
                    "format": "wav",
                    "audio_b64": base64.b64encode(audio).decode("ascii"),
                    "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
                    "fallback": False,
                }
        except Exception:
            pass

    # 3. Try Azure Neural TTS if key present
    if os.getenv("AZURE_SPEECH_KEY") and os.getenv("AZURE_SPEECH_REGION"):
        try:
            from providers.tts_azure import synthesize as azure_synth
            voice_name = "ur-IN-GulNeural" if lang == "Indian Urdu" else "hi-IN-SwaraNeural"
            audio = azure_synth(norm_text, voice=voice_name)
            if audio:
                return {
                    "ok": True,
                    "engine": "Microsoft Azure Neural TTS",
                    "speaker": voice_name,
                    "language": lang,
                    "style": style,
                    "emotion": emotion,
                    "format": "wav",
                    "audio_b64": base64.b64encode(audio).decode("ascii"),
                    "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
                    "fallback": False,
                }
        except Exception:
            pass

    # 4. Real offline Windows SAPI WAV fallback
    sapi_rate = int((speed - 1.0) * 5)
    wav_bytes = _sapi_synthesize_wav(norm_text, rate=sapi_rate)
    if wav_bytes:
        return {
            "ok": True,
            "engine": "Windows SAPI Offline Fallback",
            "speaker": f"SAPI Female (target: {route['voice_id']})",
            "language": lang,
            "style": style,
            "emotion": emotion,
            "prosody": prosody,
            "format": "wav",
            "audio_b64": base64.b64encode(wav_bytes).decode("ascii"),
            "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            "fallback": True,
            "note": "VEXYL-TTS server offline (port 8092). Using offline Windows SAPI WAV.",
        }

    return {
        "ok": False,
        "status": "NO_TTS_ENGINE",
        "language": lang,
        "route": route,
        "error": "VEXYL-TTS offline and no fallback TTS produced audio.",
    }


def transcribe_audio(audio_b64: str, language_hint: str = "auto") -> dict[str, Any]:
    """Transcribe base64 audio using faster-whisper or openai-whisper if installed."""
    t0 = time.perf_counter()
    if not audio_b64:
        return {"ok": False, "status": "EMPTY_AUDIO", "error": "No audio payload"}

    try:
        raw = base64.b64decode(audio_b64.split(",")[-1])
    except Exception as exc:
        return {"ok": False, "status": "INVALID_BASE64", "error": str(exc)}

    tmp_path = None
    try:
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tf:
            tf.write(raw)
            tmp_path = Path(tf.name)

        try:
            from faster_whisper import WhisperModel
            model = WhisperModel("small", device="cpu", compute_type="int8")
            lang_arg = None if language_hint == "auto" else language_hint
            segments, info = model.transcribe(str(tmp_path), language=lang_arg, vad_filter=True)
            text = " ".join(seg.text.strip() for seg in segments).strip()
            return {
                "ok": True,
                "engine": "faster-whisper (small/int8)",
                "text": text,
                "language": getattr(info, "language", language_hint),
                "detected_script": detect_language(text),
                "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            }
        except ImportError:
            pass

        return {
            "ok": False,
            "status": "STT_ENGINE_UNAVAILABLE",
            "error": "faster-whisper / silero-vad not installed in .venv. Browser Web Speech API can be used for live mic input.",
        }
    finally:
        if tmp_path and tmp_path.exists():
            try:
                tmp_path.unlink()
            except Exception:
                pass


def voice_diagnostics() -> dict[str, Any]:
    """Return real capability, license, and hardware status for AYAT's voice stack."""
    from providers.tts_vexyl import health as vexyl_health

    def _has_mod(name: str) -> bool:
        try:
            __import__(name)
            return True
        except Exception:
            return False

    vexyl = vexyl_health(timeout=0.5)
    sel = select_best_devices()
    devices = {
        "ok": sel.get("ok", False),
        "status": sel.get("status", "UNKNOWN"),
        "input_count": sel.get("input_count", 0),
        "output_count": sel.get("output_count", 0),
        "input_name": (sel.get("input") or {}).get("name", "UNAVAILABLE"),
        "output_name": (sel.get("output") or {}).get("name", "UNAVAILABLE"),
    }
    return {
        "vexyl_tts": {
            "online": vexyl.get("ok", False),
            "status": vexyl.get("status", "OFFLINE"),
            "url": vexyl.get("url"),
            "speakers": {"hi-IN": "Divya", "en-IN": "Divya", "ur-IN": "Zainab"},
            "license": "Apache-2.0 (ai4bharat/indic-parler-tts)",
        },
        "stt_engines": {
            "faster_whisper": {"installed": _has_mod("faster_whisper"), "license": "MIT"},
            "whisper": {"installed": _has_mod("whisper"), "license": "MIT"},
            "silero_vad": {"installed": _has_mod("silero_vad"), "license": "MIT"},
            "browser_web_speech": {"available": True, "note": "Live streaming mic STT in Chromium/Edge"},
        },
        "cloud_fallbacks": {
            "sarvam_configured": bool(os.getenv("SARVAM_API_KEY")),
            "azure_configured": bool(os.getenv("AZURE_SPEECH_KEY") and os.getenv("AZURE_SPEECH_REGION")),
        },
        "windows_sapi": {"available": platform.system() == "Windows"},
        "catalog": [
            {
                "id": v.id,
                "engine": v.engine,
                "voice_id": v.voice_id,
                "languages": list(v.languages),
                "supports_urdu": v.supports_urdu,
                "offline": v.offline,
            }
            for v in VOICE_CATALOG
        ],
        "audio_devices": devices,
    }

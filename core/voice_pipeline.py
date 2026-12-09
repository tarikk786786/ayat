"""core/voice_pipeline.py — End-to-End Voice Synthesis, STT & Diagnostics for AYAT.

Ladder (speak):
1. VEXYL-TTS (Divya / Zainab) when the local server is online
2. Sarvam Bulbul companion voices (API key)
3. Microsoft Azure Neural TTS (API key)
4. OpenAI TTS — gpt-4o-mini-tts / tts-1-hd (API key) — human, not robotic
5. Microsoft Edge Neural TTS via edge-tts — free, no key, Indian female neural
6. Windows SAPI female WAV — last-resort offline only

Ladder (listen):
1. Local faster-whisper (MIT) when installed
2. OpenAI Whisper API when a key is configured
3. Honest error if neither works (browser Web Speech is a client-side parallel path)

Created by Tarik Islam.
"""
from __future__ import annotations

import base64
import os
import platform
import subprocess
import tempfile
import threading
import time
from pathlib import Path
from typing import Any

from core.audio_intelligence import select_best_devices
from core.text_normalizer import normalize_for_vexyl
from core.voice_router import VOICE_CATALOG, detect_language, emotion_prosody, route_voice


_WHISPER_LOCK = threading.RLock()
_WHISPER_MODEL = None
_WHISPER_MODEL_NAME = "small"


def _get_whisper_model():
    global _WHISPER_MODEL
    with _WHISPER_LOCK:
        if _WHISPER_MODEL is None:
            from faster_whisper import WhisperModel
            _WHISPER_MODEL = WhisperModel(
                _WHISPER_MODEL_NAME, device="cpu", compute_type="int8"
            )
        return _WHISPER_MODEL


def _audio_payload(audio: bytes | dict | None, *, default_format: str = "wav") -> tuple[bytes | None, str]:
    """Normalize provider return shapes to (bytes, format)."""
    if not audio:
        return None, default_format
    if isinstance(audio, (bytes, bytearray)):
        return bytes(audio), default_format
    if isinstance(audio, dict):
        if not audio.get("ok", True):
            return None, default_format
        raw = audio.get("audio_bytes") or audio.get("audio") or audio.get("content")
        if isinstance(raw, str):
            try:
                raw = base64.b64decode(raw)
            except Exception:
                return None, default_format
        if isinstance(raw, (bytes, bytearray)) and len(raw) > 32:
            fmt = str(audio.get("format") or default_format).lower().lstrip(".")
            return bytes(raw), fmt
    return None, default_format


def _ok_speech(
    *,
    engine: str,
    speaker: str,
    language: str,
    style: str,
    emotion: str,
    audio: bytes,
    fmt: str,
    t0: float,
    fallback: bool = False,
    note: str = "",
) -> dict[str, Any]:
    out: dict[str, Any] = {
        "ok": True,
        "engine": engine,
        "speaker": speaker,
        "language": language,
        "style": style,
        "emotion": emotion,
        "format": fmt,
        "audio_b64": base64.b64encode(audio).decode("ascii"),
        "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
        "fallback": fallback,
    }
    if note:
        out["note"] = note
    return out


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


def _prosody_rate_pct(speed: float, emotion: str) -> str:
    pros = emotion_prosody(emotion)
    base = (speed - 1.0) * 100.0
    emo = float(str(pros.get("rate_pct", "0%")).replace("%", "") or 0)
    rate_n = int(max(-20, min(20, round(base + emo))))
    return f"{rate_n:+d}%"


def _azure_rate_pitch(speed: float, emotion: str) -> tuple[str, str]:
    pros = emotion_prosody(emotion)
    return (_prosody_rate_pct(speed, emotion), str(pros.get("pitch_pct") or "+2%"))


def _edge_rate_pitch(speed: float, emotion: str) -> tuple[str, str]:
    """Edge rate is percent; pitch must be Hz (e.g. +2Hz), not Azure +2%."""
    pros = emotion_prosody(emotion)
    pitch_pct = float(str(pros.get("pitch_pct") or "+2%").replace("%", "") or 2)
    pitch_hz = int(max(-20, min(20, round(pitch_pct * 2))))
    return (_prosody_rate_pct(speed, emotion), f"{pitch_hz:+d}Hz")


def synthesize_speech(
    text: str,
    *,
    preferred_voice: str = "",
    style: str = "warm",
    emotion: str = "calm",
    speed: float = 1.0,
) -> dict[str, Any]:
    """Synthesize speech with a human neural ladder; SAPI only as last resort."""
    t0 = time.perf_counter()
    clean = (text or "").strip()
    if not clean:
        return {"ok": False, "status": "EMPTY_TEXT", "error": "No text provided"}

    route = route_voice(clean, preferred_id=preferred_voice or None)
    lang = route["detected_language"]
    lang_code = "ur-IN" if lang == "Indian Urdu" else ("en-IN" if lang == "Indian English" else "hi-IN")
    norm_text = normalize_for_vexyl(clean, lang_code)
    preferred = (preferred_voice or "").strip().lower()

    # 1. VEXYL-TTS (Divya / Zainab)
    if preferred in ("", "auto", "vexyl_divya", "vexyl_zainab", "divya", "zainab"):
        try:
            from providers.tts_vexyl import health as vexyl_health, synthesize as vexyl_synth
            if vexyl_health(timeout=0.8).get("ok"):
                res = vexyl_synth(norm_text, lang_code=lang_code, style=style, emotion=emotion, timeout=20.0)
                audio, fmt = _audio_payload(res, default_format="wav")
                if audio:
                    return _ok_speech(
                        engine="VEXYL-TTS (Indic-Parler)",
                        speaker=str(res.get("speaker", route["voice_id"])),
                        language=lang,
                        style=style,
                        emotion=emotion,
                        audio=audio,
                        fmt=fmt,
                        t0=t0,
                    )
        except Exception:
            pass

    # 2. Sarvam companion TTS
    if preferred in ("", "auto", "simran", "ishita") and lang in ("Hindi", "Hinglish", "Indian English"):
        if os.getenv("SARVAM_API_KEY"):
            try:
                from providers.tts_sarvam import synthesize as sarvam_synth
                speaker = "ishita_enhi_companion" if preferred == "ishita" else "simran_enhi_companion"
                res = sarvam_synth(norm_text, speaker=speaker, pace=max(0.7, min(1.3, speed)))
                audio, fmt = _audio_payload(res, default_format="wav")
                if audio:
                    return _ok_speech(
                        engine="Sarvam Bulbul",
                        speaker=speaker,
                        language=lang,
                        style=style,
                        emotion=emotion,
                        audio=audio,
                        fmt=fmt,
                        t0=t0,
                    )
            except Exception:
                pass

    # 3. Azure Neural TTS
    if preferred in ("", "auto", "gul", "swara") or preferred.startswith("azure"):
        if os.getenv("AZURE_SPEECH_KEY") and os.getenv("AZURE_SPEECH_REGION"):
            try:
                from providers.tts_azure import synthesize as azure_synth
                voice_name = "ur-IN-GulNeural" if lang == "Indian Urdu" else "hi-IN-SwaraNeural"
                if preferred == "swara":
                    voice_name = "hi-IN-SwaraNeural"
                if preferred == "gul":
                    voice_name = "ur-IN-GulNeural"
                rate, pitch = _azure_rate_pitch(speed, emotion)
                res = azure_synth(norm_text, voice=voice_name, rate=rate, pitch=pitch)
                audio, fmt = _audio_payload(res, default_format="mp3")
                if audio:
                    return _ok_speech(
                        engine="Microsoft Azure Neural TTS",
                        speaker=voice_name,
                        language=lang,
                        style=style,
                        emotion=emotion,
                        audio=audio,
                        fmt=fmt,
                        t0=t0,
                    )
            except Exception:
                pass

    # 4. OpenAI TTS (ChatGPT voice family) — human neural when key present
    if preferred in ("", "auto", "openai", "nova", "shimmer", "coral", "chatgpt"):
        try:
            from providers.tts_openai import is_available as openai_ok, synthesize as openai_synth
            if openai_ok():
                voice = preferred if preferred in ("nova", "shimmer", "coral") else "nova"
                res = openai_synth(norm_text, voice=voice, speed=speed)
                audio, fmt = _audio_payload(res, default_format="mp3")
                if audio:
                    return _ok_speech(
                        engine=str(res.get("engine", "OpenAI TTS")),
                        speaker=str(res.get("speaker", voice)),
                        language=lang,
                        style=style,
                        emotion=emotion,
                        audio=audio,
                        fmt=fmt,
                        t0=t0,
                        note="OpenAI neural TTS (human-like). Configure OPENAI_API_KEY in Settings.",
                    )
        except Exception:
            pass

    # 5. Edge neural TTS — free human voice, no API key (best default vs SAPI)
    if preferred in ("", "auto", "edge", "swara_edge", "neerja", "aoede"):
        try:
            from providers.tts_edge import synthesize as edge_synth
            rate, pitch = _edge_rate_pitch(speed, emotion)
            edge_voice = ""
            if preferred == "neerja":
                edge_voice = "en-IN-NeerjaNeural"
            res = edge_synth(norm_text, lang_code=lang_code, voice=edge_voice, rate=rate, pitch=pitch)
            audio, fmt = _audio_payload(res, default_format="mp3")
            if audio:
                return _ok_speech(
                    engine="Microsoft Edge Neural TTS",
                    speaker=str(res.get("speaker", "hi-IN-SwaraNeural")),
                    language=lang,
                    style=style,
                    emotion=emotion,
                    audio=audio,
                    fmt=fmt,
                    t0=t0,
                    fallback=True,
                    note="Neural Edge voice (human). Install edge-tts if this fails offline.",
                )
        except Exception:
            pass

    # 6. Windows SAPI — robotic last resort only
    sapi_rate = int((speed - 1.0) * 5)
    wav_bytes = _sapi_synthesize_wav(norm_text, rate=sapi_rate)
    if wav_bytes:
        return _ok_speech(
            engine="Windows SAPI Offline Fallback",
            speaker=f"SAPI Female (target: {route['voice_id']})",
            language=lang,
            style=style,
            emotion=emotion,
            audio=wav_bytes,
            fmt="wav",
            t0=t0,
            fallback=True,
            note="Robotic SAPI fallback — install edge-tts or set OPENAI/SARVAM/AZURE/VEXYL for human voice.",
        )

    return {
        "ok": False,
        "status": "NO_TTS_ENGINE",
        "language": lang,
        "route": route,
        "error": (
            "No TTS engine produced audio. Install edge-tts (`pip install edge-tts`), "
            "start VEXYL-TTS, or set OPENAI_API_KEY / SARVAM_API_KEY / AZURE_SPEECH_KEY."
        ),
    }


def transcribe_audio(audio_b64: str, language_hint: str = "auto") -> dict[str, Any]:
    """Accurately transcribe one recorded utterance (local Whisper → OpenAI Whisper)."""
    t0 = time.perf_counter()
    if not audio_b64:
        return {"ok": False, "status": "EMPTY_AUDIO", "error": "No audio payload"}

    header, separator, payload = audio_b64.partition(",")
    encoded = payload if separator else audio_b64
    mime = header[5:].split(";", 1)[0].lower() if header.startswith("data:") else ""
    try:
        raw = base64.b64decode(encoded, validate=True)
    except Exception as exc:
        return {"ok": False, "status": "INVALID_BASE64", "error": str(exc)}
    if not raw:
        return {"ok": False, "status": "EMPTY_AUDIO", "error": "Decoded audio is empty"}
    if len(raw) > 20 * 1024 * 1024:
        return {"ok": False, "status": "AUDIO_TOO_LARGE", "error": "Audio upload exceeds 20 MB"}

    suffix = ".webm" if "webm" in mime else (".ogg" if "ogg" in mime else (".mp3" if "mpeg" in mime or "mp3" in mime else ".wav"))
    tmp_path = None
    try:
        with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tf:
            tf.write(raw)
            tmp_path = Path(tf.name)

        # 1) Local faster-whisper
        try:
            from faster_whisper import WhisperModel  # availability check
            del WhisperModel
            model = _get_whisper_model()
            hint = (language_hint or "auto").strip().lower()
            language_map = {
                "auto": None, "hinglish": None, "hi-in": "hi",
                "hindi": "hi", "hi": "hi", "indian hindi": "hi",
                "ur-in": "ur", "urdu": "ur", "indian urdu": "ur", "ur": "ur",
                "en-in": "en", "indian english": "en", "english": "en", "en": "en",
            }
            lang_arg = language_map.get(hint, hint if hint else None)
            with _WHISPER_LOCK:
                segments, info = model.transcribe(
                    str(tmp_path),
                    language=lang_arg,
                    beam_size=5,
                    temperature=0.0,
                    initial_prompt=(
                        "Natural Indian conversation in Hindi, Hinglish, Urdu, "
                        "or Indian English. Names and terms may include Tarik, "
                        "Tariq, AYAT, AI, software, coding, and voice assistant. "
                        "Preserve the words actually spoken; do not translate."
                    ),
                    vad_filter=True,
                    vad_parameters={"min_silence_duration_ms": 400, "speech_pad_ms": 300},
                    condition_on_previous_text=False,
                    no_speech_threshold=0.55,
                    compression_ratio_threshold=2.4,
                )
                segment_list = list(segments)
            text = " ".join(seg.text.strip() for seg in segment_list).strip()
            if text:
                return {
                    "ok": True,
                    "engine": f"faster-whisper ({_WHISPER_MODEL_NAME}/int8, beam=5)",
                    "text": text,
                    "language": getattr(info, "language", language_hint),
                    "language_probability": round(float(getattr(info, "language_probability", 0.0) or 0.0), 4),
                    "detected_script": detect_language(text),
                    "segment_count": len(segment_list),
                    "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
                }
        except ImportError:
            pass
        except Exception:
            pass

        # 2) OpenAI Whisper API
        try:
            from providers.tts_openai import is_available as openai_ok, transcribe as openai_stt
            if openai_ok():
                res = openai_stt(tmp_path, language_hint=language_hint)
                if res.get("ok") and res.get("text"):
                    text = str(res["text"]).strip()
                    return {
                        "ok": True,
                        "engine": res.get("engine", "OpenAI Whisper API"),
                        "text": text,
                        "language": res.get("language", language_hint),
                        "detected_script": detect_language(text),
                        "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
                    }
                if res.get("status") == "NO_SPEECH":
                    return {
                        "ok": False,
                        "status": "NO_SPEECH",
                        "error": "No clear speech was detected. Please repeat a little closer to the microphone.",
                        "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
                    }
        except Exception:
            pass

        return {
            "ok": False,
            "status": "STT_ENGINE_UNAVAILABLE",
            "error": (
                "No speech engine could transcribe this clip. Install faster-whisper "
                "(`pip install faster-whisper`) or set OPENAI_API_KEY for Whisper API. "
                "In Chrome/Edge you can also use the browser live mic path."
            ),
            "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
        }
    except Exception as exc:
        return {
            "ok": False,
            "status": "TRANSCRIPTION_FAILED",
            "error": f"{type(exc).__name__}: {str(exc)[:240]}",
            "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
        }
    finally:
        if tmp_path and tmp_path.exists():
            try:
                tmp_path.unlink()
            except Exception:
                pass


def _silero_diag() -> dict[str, Any]:
    """Honest Silero VAD status — package may be missing; energy fallback still works."""
    try:
        from core.human_voice import vad_silero
        st = vad_silero.status()
        # Probe a short silence frame so backend is reported without claiming speech.
        import numpy as np
        probe = vad_silero.is_speech(np.zeros(512, dtype=np.float32), sample_rate=16000)
        st = {**st, "probe_backend": probe.get("backend"), "probe_speech": bool(probe.get("speech")), "license": "MIT"}
        return st
    except Exception as exc:
        return {
            "installed": False,
            "ready": False,
            "status": "optional",
            "note": f"Silero adapter unavailable: {type(exc).__name__}: {exc}",
            "license": "MIT",
            "github": "https://github.com/snakers4/silero-vad",
        }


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
        "inputs": sel.get("inputs") or [],
        "outputs": sel.get("outputs") or [],
    }
    openai_ready = False
    edge_ready = False
    try:
        from providers.tts_openai import is_available as openai_ok
        openai_ready = bool(openai_ok())
    except Exception:
        pass
    try:
        from providers.tts_edge import is_available as edge_ok
        edge_ready = bool(edge_ok())
    except Exception:
        pass

    return {
        "vexyl_tts": {
            "online": vexyl.get("ok", False),
            "status": vexyl.get("status", "OFFLINE"),
            "url": vexyl.get("url"),
            "speakers": {"hi-IN": "Divya", "en-IN": "Divya", "ur-IN": "Zainab"},
            "license": "Apache-2.0 (ai4bharat/indic-parler-tts)",
        },
        "neural_tts": {
            "edge_tts": {
                "installed": edge_ready,
                "voices": ["hi-IN-SwaraNeural", "en-IN-NeerjaNeural", "ur-IN-GulNeural"],
                "note": "Free human neural TTS — preferred over Windows SAPI",
                "repo": "https://github.com/rany2/edge-tts",
            },
            "openai_tts": {
                "configured": openai_ready,
                "voices": ["nova", "shimmer", "coral"],
                "models": ["gpt-4o-mini-tts", "tts-1-hd"],
                "note": "ChatGPT-class neural speech when OPENAI_API_KEY is set",
            },
        },
        "stt_engines": {
            "faster_whisper": {"installed": _has_mod("faster_whisper"), "license": "MIT"},
            "whisper": {"installed": _has_mod("whisper"), "license": "MIT"},
            "openai_whisper_api": {"configured": openai_ready, "license": "OpenAI API"},
            "silero_vad": _silero_diag(),
            "browser_media_recorder": {
                "available": True,
                "note": "Captures utterances → server Whisper / OpenAI Whisper",
            },
            "browser_web_speech": {
                "available": True,
                "note": "Chrome/Edge live recognition used as a fast client-side listen path (hi-IN / en-IN)",
            },
            "whisper_model": {"name": _WHISPER_MODEL_NAME, "loaded": _WHISPER_MODEL is not None, "beam_size": 5},
        },
        "cloud_fallbacks": {
            "sarvam_configured": bool(os.getenv("SARVAM_API_KEY")),
            "azure_configured": bool(os.getenv("AZURE_SPEECH_KEY") and os.getenv("AZURE_SPEECH_REGION")),
            "openai_configured": openai_ready,
            "edge_tts_installed": edge_ready,
        },
        "windows_sapi": {
            "available": platform.system() == "Windows",
            "note": "Last-resort robotic fallback only — Edge/OpenAI preferred",
        },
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
        "speak_ladder": [
            "VEXYL-TTS", "Sarvam", "Azure Neural", "OpenAI TTS", "Edge Neural", "Windows SAPI"
        ],
        "listen_ladder": [
            "Browser Web Speech (hi-IN/en-IN)", "faster-whisper", "OpenAI Whisper API"
        ],
    }

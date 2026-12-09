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
import threading
import time
from pathlib import Path
from typing import Any

from core.audio_intelligence import select_best_devices
from core.text_normalizer import normalize_for_vexyl
from core.voice_router import VOICE_CATALOG, detect_language, emotion_prosody, route_voice


# The dashboard may submit several utterances in one session. Loading the
# Whisper weights on every request added seconds of delay and repeatedly
# downloaded/initialized the same model. Keep one CPU model in memory and
# serialize inference because the same CTranslate2 instance is shared.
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


def _audio_payload(res: Any, default_format: str = "wav") -> tuple[bytes | None, str]:
    """Normalize bytes or provider result dict into (audio_bytes, format)."""
    if isinstance(res, (bytes, bytearray)) and len(res) > 0:
        return bytes(res), default_format
    if isinstance(res, dict) and res.get("ok") and isinstance(res.get("audio_bytes"), (bytes, bytearray)):
        return bytes(res["audio_bytes"]), str(res.get("format") or default_format)
    return None, default_format


def _sapi_synthesize_wav(text: str, rate: int = 0, culture: str = "hi-IN") -> tuple[bytes | None, str, str]:
    """Use only an installed female Windows SAPI voice matching the requested supported locale."""
    if platform.system() != "Windows":
        return None, "", "Not running on Windows"
    tmp_path = None
    try:
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tf:
            tmp_path = Path(tf.name)
        safe_txt = (text or "").replace("'", "''")
        ps_script = (
            "Add-Type -AssemblyName System.Speech; "
            "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
            "$voices = $s.GetInstalledVoices() | Where-Object { $_.Enabled -and $_.VoiceInfo.Gender -eq 'Female' }; "
            f"$v = $voices | Where-Object {{ $_.VoiceInfo.Culture.Name -eq '{culture}' }} | Select-Object -First 1; "
            f"if (-not $v) {{ [Console]::Error.WriteLine('No enabled Windows SAPI female voice found for locale {culture}'); exit 2 }}; "
            "$s.SelectVoice($v.VoiceInfo.Name); "
            f"$s.Rate = {max(-5, min(5, int(rate)))}; "
            f"$s.SetOutputToWaveFile('{str(tmp_path)}'); "
            f"$s.Speak('{safe_txt}'); "
            "Write-Output $v.VoiceInfo.Name; "
            "$s.Dispose()"
        )
        res = subprocess.run(
            ["powershell", "-NoProfile", "-Command", ps_script],
            capture_output=True,
            text=True,
            timeout=15,
        )
        chosen_voice = (res.stdout or "").strip().splitlines()[-1] if (res.stdout or "").strip() else "Windows SAPI Female"
        if res.returncode == 0 and tmp_path.exists() and tmp_path.stat().st_size > 44:
            return tmp_path.read_bytes(), chosen_voice, ""
        err = (res.stderr or "").strip()[:200] or f"SAPI exited with code {res.returncode}"
        return None, chosen_voice, err
    except Exception as exc:
        return None, "", f"{type(exc).__name__}: {exc}"
    finally:
        if tmp_path and tmp_path.exists():
            try:
                tmp_path.unlink()
            except Exception:
                pass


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
    if not route.get("supported_spoken_language", False):
        return {
            "ok": False,
            "status": "UNSUPPORTED_SPOKEN_LANGUAGE",
            "language": lang,
            "route": route,
            "error": "AYAT voice interaction supports Hinglish and Urdu only. No unrelated voice fallback was used.",
        }
    lang_code = "ur-IN" if lang == "Indian Urdu" else "hi-IN"
    norm_text = normalize_for_vexyl(clean, lang_code)
    prosody = emotion_prosody(emotion)
    attempts: list[dict[str, str]] = []

    # 1. Try VEXYL-TTS (Divya / Zainab)
    try:
        from providers.tts_vexyl import health as vexyl_health, synthesize as vexyl_synth
        vh = vexyl_health(timeout=0.8)
        if vh.get("ok"):
            res = vexyl_synth(norm_text, lang_code=lang_code, style=style, emotion=emotion, timeout=20.0)
            if res.get("ok") and res.get("audio_bytes"):
                return {
                    "ok": True,
                    "engine": "VEXYL-TTS (Indic-Parler)",
                    "speaker": res.get("speaker", route["voice_id"]),
                    "voice_gender": "female",
                    "language": lang,
                    "style": style,
                    "emotion": emotion,
                    "format": res.get("format", "wav"),
                    "audio_b64": base64.b64encode(res["audio_bytes"]).decode("ascii"),
                    "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
                    "fallback": False,
                    "attempts": attempts,
                }
            attempts.append({"engine": "VEXYL-TTS", "status": str(res.get("status") or "FAILED"), "error": str(res.get("error") or "No audio bytes")})
        else:
            attempts.append({"engine": "VEXYL-TTS", "status": str(vh.get("status") or "OFFLINE"), "error": str(vh.get("error") or "VEXYL server offline")})
    except Exception as exc:
        attempts.append({"engine": "VEXYL-TTS", "status": "ERROR", "error": f"{type(exc).__name__}: {exc}"})

    # 2. Try Sarvam if key present (Hinglish only — Urdu uses ur-IN engines)
    if os.getenv("SARVAM_API_KEY") and lang == "Hinglish":
        try:
            from providers.tts_sarvam import synthesize as sarvam_synth
            sarvam_res = sarvam_synth(
                norm_text,
                speaker="simran_enhi_companion",
                pace=max(0.7, min(1.3, float(speed))),
                language_code="hi-IN",
            )
            audio, fmt = _audio_payload(sarvam_res, default_format="wav")
            if audio and len(audio) > 44:
                return {
                    "ok": True,
                    "engine": "Sarvam Bulbul V4 Flash",
                    "speaker": (sarvam_res.get("speaker") if isinstance(sarvam_res, dict) else None) or "simran_enhi_companion",
                    "voice_gender": "female",
                    "language": lang,
                    "style": style,
                    "emotion": emotion,
                    "format": fmt,
                    "audio_b64": base64.b64encode(audio).decode("ascii"),
                    "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
                    "fallback": True,
                    "attempts": attempts,
                }
            err_detail = sarvam_res.get("error") if isinstance(sarvam_res, dict) else "Empty Sarvam audio"
            attempts.append({"engine": "Sarvam TTS", "status": str((sarvam_res or {}).get("status") or "FAILED"), "error": str(err_detail)})
        except Exception as exc:
            attempts.append({"engine": "Sarvam TTS", "status": "ERROR", "error": f"{type(exc).__name__}: {exc}"})

    # 3. Try Azure Neural TTS (Urdu-specific only — never route Hinglish to Hindi-only Swara)
    if lang == "Indian Urdu" and os.getenv("AZURE_SPEECH_KEY") and os.getenv("AZURE_SPEECH_REGION"):
        try:
            from providers.tts_azure import synthesize as azure_synth
            voice_name = "ur-IN-GulNeural"
            azure_res = azure_synth(norm_text, voice=voice_name)
            audio, fmt = _audio_payload(azure_res, default_format="mp3")
            if audio and len(audio) > 44:
                return {
                    "ok": True,
                    "engine": "Microsoft Azure Neural TTS",
                    "speaker": (azure_res.get("voice") if isinstance(azure_res, dict) else None) or voice_name,
                    "voice_gender": "female",
                    "language": lang,
                    "style": style,
                    "emotion": emotion,
                    "format": fmt,
                    "audio_b64": base64.b64encode(audio).decode("ascii"),
                    "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
                    "fallback": True,
                    "attempts": attempts,
                }
            err_detail = azure_res.get("error") if isinstance(azure_res, dict) else "Empty Azure audio"
            attempts.append({"engine": "Azure Neural TTS", "status": str((azure_res or {}).get("status") or "FAILED"), "error": str(err_detail)})
        except Exception as exc:
            attempts.append({"engine": "Azure Neural TTS", "status": "ERROR", "error": f"{type(exc).__name__}: {exc}"})

    # 4. Try Edge Neural TTS if edge-tts is installed (strict Urdu / Hinglish locale match)
    try:
        from providers.tts_edge import is_available as edge_available, synthesize as edge_synth
        if edge_available():
            edge_res = edge_synth(
                norm_text,
                lang_code=lang_code,
                rate=str(prosody.get("rate_pct", "-4%")),
                pitch=str(prosody.get("pitch_pct", "+2%")),
            )
            audio, fmt = _audio_payload(edge_res, default_format="mp3")
            if audio and len(audio) > 64:
                return {
                    "ok": True,
                    "engine": str(edge_res.get("engine") or "Microsoft Edge Neural TTS"),
                    "speaker": str(edge_res.get("speaker") or "Edge Neural"),
                    "voice_gender": "female",
                    "language": lang,
                    "style": style,
                    "emotion": emotion,
                    "format": fmt,
                    "audio_b64": base64.b64encode(audio).decode("ascii"),
                    "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
                    "fallback": True,
                    "attempts": attempts,
                }
            attempts.append({"engine": "Edge Neural TTS", "status": str(edge_res.get("status") or "FAILED"), "error": str(edge_res.get("error") or "No audio")})
        else:
            attempts.append({"engine": "Edge Neural TTS", "status": "NOT_INSTALLED", "error": "edge-tts package not installed"})
    except Exception as exc:
        attempts.append({"engine": "Edge Neural TTS", "status": "ERROR", "error": f"{type(exc).__name__}: {exc}"})

    # 5. Try OpenAI TTS if OPENAI_API_KEY is configured
    try:
        from providers.tts_openai import is_available as oai_available, synthesize as oai_synth
        if oai_available():
            oai_res = oai_synth(norm_text, speed=speed)
            audio, fmt = _audio_payload(oai_res, default_format="mp3")
            if audio and len(audio) > 64:
                return {
                    "ok": True,
                    "engine": str(oai_res.get("engine") or "OpenAI TTS"),
                    "speaker": str(oai_res.get("speaker") or "nova"),
                    "voice_gender": "female",
                    "language": lang,
                    "style": style,
                    "emotion": emotion,
                    "format": fmt,
                    "audio_b64": base64.b64encode(audio).decode("ascii"),
                    "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
                    "fallback": True,
                    "attempts": attempts,
                }
            attempts.append({"engine": "OpenAI TTS", "status": str(oai_res.get("status") or "FAILED"), "error": str(oai_res.get("error") or "No audio")})
    except Exception as exc:
        attempts.append({"engine": "OpenAI TTS", "status": "ERROR", "error": f"{type(exc).__name__}: {exc}"})

    # 6. Real offline Windows SAPI WAV fallback (strict locale-matched female voice only)
    sapi_rate = int((speed - 1.0) * 5)
    wav_bytes, sapi_voice, sapi_err = _sapi_synthesize_wav(norm_text, rate=sapi_rate, culture=lang_code)
    if wav_bytes:
        return {
            "ok": True,
            "engine": "Windows SAPI Female Fallback",
            "speaker": sapi_voice or f"SAPI Female (target: {route['voice_id']})",
            "voice_gender": "female",
            "language": lang,
            "style": style,
            "emotion": emotion,
            "prosody": prosody,
            "format": "wav",
            "audio_b64": base64.b64encode(wav_bytes).decode("ascii"),
            "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            "fallback": True,
            "attempts": attempts,
            "note": f"Using Windows SAPI female voice ({sapi_voice}).",
        }
    if sapi_err:
        attempts.append({"engine": "Windows SAPI", "status": "FAILED", "error": sapi_err})

    return {
        "ok": False,
        "status": "NO_TTS_ENGINE",
        "language": lang,
        "route": route,
        "attempts": attempts,
        "error": "; ".join(f"{a['engine']}: {a['error']}" for a in attempts) or "No TTS engine produced audio.",
    }


def transcribe_audio(audio_b64: str, language_hint: str = "auto") -> dict[str, Any]:
    """Accurately transcribe one recorded utterance with cached multilingual Whisper."""
    t0 = time.perf_counter()
    if not audio_b64:
        return {"ok": False, "status": "EMPTY_AUDIO", "error": "No audio payload"}

    # Accept data URLs from MediaRecorder as well as plain base64. Keep a
    # conservative request limit so a malformed client cannot exhaust memory.
    header, separator, payload = audio_b64.partition(",")
    encoded = payload if separator else audio_b64
    mime = header[5:].split(";", 1)[0].lower() if header.startswith("data:") else ""
    try:
        raw = base64.b64decode(encoded, validate=True)
    except Exception as exc:
        return {"ok": False, "status": "INVALID_BASE64", "error": str(exc)}
    if not raw or len(raw) < 250:
        return {"ok": False, "status": "EMPTY_AUDIO", "error": "Decoded audio is empty or too short"}
    if len(raw) > 20 * 1024 * 1024:
        return {"ok": False, "status": "AUDIO_TOO_LARGE", "error": "Audio upload exceeds 20 MB"}

    sarvam_key = (os.getenv("SARVAM_API_KEY") or "").strip()
    if sarvam_key:
        try:
            import httpx
            files = {"file": ("audio.wav", raw, "audio/wav")}
            data: dict[str, str] = {"model": "saaras:v2.5"}
            if language_hint and language_hint != "auto":
                data["language_code"] = language_hint
            r = httpx.post(
                "https://api.sarvam.ai/speech-to-text",
                headers={"api-subscription-key": sarvam_key},
                data=data,
                files=files,
                timeout=15.0,
            )
            if r.status_code == 200:
                payload_sarvam = r.json()
                text_sarvam = str(payload_sarvam.get("transcript", "")).strip()
                if text_sarvam:
                    lang_code = str(payload_sarvam.get("language_code") or language_hint)
                    return {
                        "ok": True,
                        "engine": "Sarvam Saaras v2.5",
                        "text": text_sarvam,
                        "language": lang_code,
                        "detected_script": detect_language(text_sarvam),
                        "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
                    }
        except Exception:
            pass

    # MediaRecorder commonly emits WebM/Opus in Chromium. Preserve the real
    # container extension; labelling WebM bytes as WAV breaks audio decoding.
    suffix = ".webm" if "webm" in mime else (".ogg" if "ogg" in mime else ".wav")
    tmp_path = None
    try:
        with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tf:
            tf.write(raw)
            tmp_path = Path(tf.name)

        try:
            from faster_whisper import WhisperModel  # availability check only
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
                        "Natural Indian conversation in Hinglish or Urdu. "
                        "Names and terms may include Tarik, Tariq, AYAT, AI, software, coding, and voice assistant. "
                        "Preserve the words actually spoken; do not translate."
                    ),
                    vad_filter=True,
                    vad_parameters={"min_silence_duration_ms": 500, "speech_pad_ms": 250},
                    condition_on_previous_text=False,
                    no_speech_threshold=0.6,
                    compression_ratio_threshold=2.4,
                )
                segment_list = list(segments)
            text = " ".join(seg.text.strip() for seg in segment_list).strip()
            if not text:
                return {
                    "ok": False,
                    "status": "NO_SPEECH",
                    "error": "No clear speech was detected. Please repeat the unclear part.",
                    "language": getattr(info, "language", language_hint),
                    "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
                }
            avg_logprob = sum(float(getattr(seg, "avg_logprob", -0.3) or -0.3) for seg in segment_list) / max(1, len(segment_list))
            avg_no_speech = sum(float(getattr(seg, "no_speech_prob", 0.0) or 0.0) for seg in segment_list) / max(1, len(segment_list))
            uncertain = bool(avg_logprob < -1.15 or avg_no_speech > 0.72)
            return {
                "ok": True,
                "engine": f"faster-whisper ({_WHISPER_MODEL_NAME}/int8, beam=5)",
                "text": text,
                "language": getattr(info, "language", language_hint),
                "language_probability": round(float(getattr(info, "language_probability", 0.0) or 0.0), 4),
                "confidence": round(max(0.0, min(1.0, 1.0 + (avg_logprob / 2.0))), 3),
                "uncertain": uncertain,
                "detected_script": detect_language(text),
                "segment_count": len(segment_list),
                "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            }
        except ImportError:
            return {
                "ok": False,
                "status": "STT_ENGINE_UNAVAILABLE",
                "error": "faster-whisper is not installed in this environment. Install it from the voice provider settings.",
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
    wake_info = {"installed": False, "ready": False, "model": "", "label": "", "custom_model_present": False}
    try:
        from core.wake_word import (
            _custom_model_candidates,
            active_wake_model,
            is_installed as ww_installed,
            is_ready as ww_ready,
            wake_phrase_label,
        )
        wake_info = {
            "installed": ww_installed(),
            "ready": ww_ready(),
            "model": active_wake_model(),
            "label": wake_phrase_label(),
            "custom_model_present": any(p.is_file() for p in _custom_model_candidates()),
        }
    except Exception:
        pass

    return {
        "supported_spoken_languages": ["Hinglish", "Urdu"],
        "speak_ladder": [
            "VEXYL-TTS (Divya/Zainab)",
            "Sarvam Bulbul V4 Flash (Hinglish)",
            "Microsoft Azure Neural TTS (Urdu ur-IN-GulNeural)",
            "Microsoft Edge Neural TTS",
            "OpenAI TTS",
            "Windows SAPI Female (hi-IN / ur-IN exact locale)",
        ],
        "vexyl_tts": {
            "online": vexyl.get("ok", False),
            "status": vexyl.get("status", "OFFLINE"),
            "url": vexyl.get("url"),
            "speakers": {"hi-IN": "Divya", "en-IN": "Divya", "ur-IN": "Zainab"},
            "license": "Apache-2.0 (ai4bharat/indic-parler-tts)",
        },
        "stt_engines": {
            "sarvam_saaras": {"installed": bool(os.getenv("SARVAM_API_KEY")), "license": "Commercial API (22 Indic + EN)"},
            "faster_whisper": {"installed": _has_mod("faster_whisper"), "license": "MIT"},
            "whisper": {"installed": _has_mod("whisper"), "license": "MIT"},
            "silero_vad": {"installed": _has_mod("silero_vad"), "license": "MIT"},
            "browser_media_recorder": {
                "available": True,
                "note": "Captures complete utterances; server-side multilingual faster-whisper performs recognition",
            },
            "browser_web_speech": {
                "available": False,
                "note": "Not used for AYAT dashboard transcription because it pins a single browser language and weakens Hindi/Hinglish/Urdu code-switching",
            },
            "whisper_model": {"name": _WHISPER_MODEL_NAME, "loaded": _WHISPER_MODEL is not None, "beam_size": 5},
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
        "wake_word": wake_info,
    }

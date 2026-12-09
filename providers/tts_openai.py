"""providers/tts_openai.py — OpenAI TTS + Whisper STT adapters.

Human-like cloud speech when OPENAI_API_KEY (or openai_compat provider creds)
are configured. Prefer gpt-4o-mini-tts / tts-1-hd with a warm female voice
(`nova` / `shimmer`) over robotic local SAPI.

Created by Tarik Islam.
"""
from __future__ import annotations

import base64
import os
from pathlib import Path
from typing import Any

# Warm, natural female-leaning OpenAI voices.
OPENAI_TTS_VOICES = ("nova", "shimmer", "coral", "alloy", "sage", "echo", "fable", "onyx")
DEFAULT_VOICE = "nova"


def _resolve_openai_key() -> str:
    key = (os.getenv("OPENAI_API_KEY") or "").strip()
    if key:
        return key
    try:
        from memory.config_manager import get_provider_config, load_api_keys

        cfg = load_api_keys()
        for name in ("OPENAI_API_KEY", "openai_api_key", "openai_key"):
            val = str(cfg.get(name) or "").strip()
            if val:
                return val
        for pid in (
            "openai_compat@openai",
            "openai_compat@chatgpt",
            "openai",
            "openai_compat",
        ):
            c = get_provider_config(pid)
            val = str(c.get("api_key") or c.get("key") or "").strip()
            if val:
                return val
    except Exception:
        pass
    return ""


def _base_url() -> str:
    url = (os.getenv("OPENAI_BASE_URL") or "").strip().rstrip("/")
    if url:
        return url
    try:
        from memory.config_manager import get_provider_config

        for pid in ("openai_compat@openai", "openai", "openai_compat"):
            c = get_provider_config(pid)
            u = str(c.get("base_url") or c.get("url") or "").strip().rstrip("/")
            if u:
                return u
    except Exception:
        pass
    return "https://api.openai.com/v1"


def is_available() -> bool:
    return bool(_resolve_openai_key())


def synthesize(
    text: str,
    *,
    voice: str = DEFAULT_VOICE,
    model: str = "",
    speed: float = 1.0,
    timeout: float = 30.0,
) -> dict[str, Any]:
    """OpenAI TTS → MP3 bytes. Prefers gpt-4o-mini-tts, falls back to tts-1-hd."""
    clean = (text or "").strip()
    if not clean:
        return {"ok": False, "status": "EMPTY_TEXT", "error": "No text"}
    key = _resolve_openai_key()
    if not key:
        return {"ok": False, "status": "UNCONFIGURED", "error": "OPENAI_API_KEY not set"}

    from core.pronunciation import apply_pronunciation
    import httpx

    speech = apply_pronunciation(clean, engine="sarvam", locale="en-IN")["pronunciation_text"]
    chosen = voice if voice in OPENAI_TTS_VOICES else DEFAULT_VOICE
    models = [m for m in (model, "gpt-4o-mini-tts", "tts-1-hd", "tts-1") if m]
    # de-dupe preserving order
    seen: set[str] = set()
    model_list = []
    for m in models:
        if m not in seen:
            seen.add(m)
            model_list.append(m)

    headers = {
        "Authorization": f"Bearer {key}",
        "Content-Type": "application/json",
    }
    last_err = ""
    for mid in model_list:
        payload: dict[str, Any] = {
            "model": mid,
            "input": speech[:4000],
            "voice": chosen,
            "response_format": "mp3",
            "speed": max(0.75, min(1.25, float(speed or 1.0))),
        }
        if mid.startswith("gpt-4o"):
            payload["instructions"] = (
                "Speak as a warm, caring Indian Muslim woman companion. "
                "Natural Hinglish cadence when the text mixes Hindi and English. "
                "Soft, human, never robotic or announcer-like."
            )
        try:
            r = httpx.post(
                f"{_base_url()}/audio/speech",
                headers=headers,
                json=payload,
                timeout=timeout,
            )
            if r.status_code == 200 and r.content and len(r.content) > 64:
                return {
                    "ok": True,
                    "status": "OK",
                    "engine": f"OpenAI TTS ({mid})",
                    "speaker": chosen,
                    "audio_bytes": r.content,
                    "format": "mp3",
                }
            last_err = f"HTTP_{r.status_code}: {r.text[:200]}"
        except Exception as exc:
            last_err = f"{type(exc).__name__}: {str(exc)[:200]}"
    return {"ok": False, "status": "ERROR", "error": last_err or "OpenAI TTS failed"}


def transcribe(
    audio_path: str | Path,
    *,
    language_hint: str = "auto",
    timeout: float = 45.0,
) -> dict[str, Any]:
    """OpenAI Whisper API transcription fallback when local faster-whisper is unavailable."""
    key = _resolve_openai_key()
    if not key:
        return {"ok": False, "status": "UNCONFIGURED", "error": "OPENAI_API_KEY not set"}

    path = Path(audio_path)
    if not path.exists() or path.stat().st_size < 64:
        return {"ok": False, "status": "EMPTY_AUDIO", "error": "Audio file missing or empty"}

    import httpx

    lang = (language_hint or "auto").strip().lower()
    language = None
    if lang in ("hi", "hindi", "hi-in", "indian hindi"):
        language = "hi"
    elif lang in ("ur", "urdu", "ur-in", "indian urdu"):
        language = "ur"
    elif lang in ("en", "english", "en-in", "indian english"):
        language = "en"

    data: dict[str, Any] = {
        "model": "whisper-1",
        "response_format": "json",
        "prompt": (
            "Natural Indian conversation in Hindi, Hinglish, Urdu, or Indian English. "
            "Names may include Tarik, Tariq, AYAT. Preserve spoken words; do not translate."
        ),
    }
    if language:
        data["language"] = language

    try:
        with path.open("rb") as fh:
            files = {"file": (path.name, fh, "application/octet-stream")}
            r = httpx.post(
                f"{_base_url()}/audio/transcriptions",
                headers={"Authorization": f"Bearer {key}"},
                data=data,
                files=files,
                timeout=timeout,
            )
        if r.status_code != 200:
            return {"ok": False, "status": f"HTTP_{r.status_code}", "error": r.text[:240]}
        payload = r.json()
        text = str(payload.get("text") or "").strip()
        if not text:
            return {"ok": False, "status": "NO_SPEECH", "error": "No clear speech detected"}
        return {
            "ok": True,
            "engine": "OpenAI Whisper API (whisper-1)",
            "text": text,
            "language": language or language_hint,
        }
    except Exception as exc:
        return {"ok": False, "status": "ERROR", "error": f"{type(exc).__name__}: {str(exc)[:240]}"}


def audio_b64_preview(audio_bytes: bytes) -> str:
    return base64.b64encode(audio_bytes).decode("ascii")

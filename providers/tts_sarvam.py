"""providers/tts_sarvam.py — Sarvam AI Bulbul V3/V4 Companion TTS Adapter.

Supports Indian female companion voices (simran_enhi_companion, ishita_enhi_companion,
priya, ritu) for Hinglish, Hindi, and Indian English. Never claims Urdu support.
Requires SARVAM_API_KEY in environment or config; fails gracefully when absent.
"""
from __future__ import annotations

import base64
import os
from typing import Any

import httpx

SARVAM_SPEAKERS = (
    "simran_enhi_companion",
    "ishita_enhi_companion",
    "priya",
    "ritu",
)
DEFAULT_SARVAM_SPEAKER = "simran_enhi_companion"


def is_available() -> bool:
    return bool(os.getenv("SARVAM_API_KEY", "").strip())


def synthesize(
    text: str,
    *,
    speaker: str = DEFAULT_SARVAM_SPEAKER,
    pace: float = 0.98,
    pitch: float = 0.0,
    language_code: str = "hi-IN",
    timeout: float = 15.0,
) -> dict[str, Any]:
    """Call Sarvam Bulbul TTS API and return WAV bytes or a structured error."""
    key = os.getenv("SARVAM_API_KEY", "").strip()
    if not key:
        return {"ok": False, "status": "UNCONFIGURED", "error": "SARVAM_API_KEY not set"}

    from core.pronunciation import apply_pronunciation
    speech_text = apply_pronunciation(text.strip(), engine="sarvam", locale=language_code)["pronunciation_text"]
    spk = speaker if speaker in SARVAM_SPEAKERS else DEFAULT_SARVAM_SPEAKER
    payload = {
        "inputs": [speech_text],
        "target_language_code": language_code,
        "speaker": spk,
        "pace": max(0.7, min(1.3, float(pace))),
        "pitch": max(-0.5, min(0.5, float(pitch))),
        "enable_preprocessing": True,
        "model": "bulbul:v2",
    }
    try:
        r = httpx.post(
            "https://api.sarvam.ai/text-to-speech",
            headers={"api-subscription-key": key, "Content-Type": "application/json"},
            json=payload,
            timeout=timeout,
        )
        if r.status_code != 200:
            return {"ok": False, "status": f"HTTP_{r.status_code}", "error": r.text[:240]}
        data = r.json()
        audios = data.get("audios") or []
        if not audios:
            return {"ok": False, "status": "EMPTY_AUDIO", "error": "No audio returned"}
        return {
            "ok": True,
            "status": "OK",
            "speaker": spk,
            "audio_bytes": base64.b64decode(audios[0]),
            "format": "wav",
        }
    except Exception as e:
        return {"ok": False, "status": "ERROR", "error": str(e)}

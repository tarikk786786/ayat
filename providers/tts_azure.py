"""providers/tts_azure.py — Microsoft Azure Neural TTS Adapter for Indian Urdu & Hindi.

Primary Indian Urdu voice: ur-IN-GulNeural.
Alternative Hindi voice: hi-IN-SwaraNeural.
Requires AZURE_SPEECH_KEY and AZURE_SPEECH_REGION; fails gracefully when absent.
"""
from __future__ import annotations

import html
import os
from typing import Any

import httpx

AZURE_VOICES = {
    "urdu": "ur-IN-GulNeural",
    "hindi": "hi-IN-SwaraNeural",
}


def is_available() -> bool:
    return bool(os.getenv("AZURE_SPEECH_KEY", "").strip() and os.getenv("AZURE_SPEECH_REGION", "").strip())


def build_ssml(text: str, voice: str = "ur-IN-GulNeural", rate: str = "0%", pitch: str = "0%") -> str:
    import re
    lang = "ur-IN" if voice.startswith("ur-") else "hi-IN"
    safe = html.escape(text.strip())
    safe = re.sub(
        r"\b(Tarik|Tariq)\s+Islam\b",
        r"<phoneme alphabet='ipa' ph='ˈt̪ɑː.rɪk ɪsˈlɑːm'>\1 Islam</phoneme>",
        safe,
        flags=re.IGNORECASE,
    )
    safe = re.sub(
        r"\b(Tarik|Tariq)\b(?![^<]*</phoneme>)",
        r"<phoneme alphabet='ipa' ph='ˈt̪ɑː.rɪk'>\1</phoneme>",
        safe,
        flags=re.IGNORECASE,
    )
    return (
        f"<speak version='1.0' xml:lang='{lang}'>"
        f"<voice xml:lang='{lang}' name='{voice}'>"
        f"<prosody rate='{rate}' pitch='{pitch}'>{safe}</prosody>"
        f"</voice></speak>"
    )


def synthesize(
    text: str,
    *,
    voice: str = "ur-IN-GulNeural",
    rate: str = "-4%",
    pitch: str = "+2%",
    timeout: float = 15.0,
) -> dict[str, Any]:
    key = os.getenv("AZURE_SPEECH_KEY", "").strip()
    region = os.getenv("AZURE_SPEECH_REGION", "").strip()
    if not key or not region:
        return {"ok": False, "status": "UNCONFIGURED", "error": "AZURE_SPEECH_KEY or AZURE_SPEECH_REGION not set"}

    ssml = build_ssml(text, voice=voice, rate=rate, pitch=pitch)
    url = f"https://{region}.tts.speech.microsoft.com/cognitiveservices/v1"
    headers = {
        "Ocp-Apim-Subscription-Key": key,
        "Content-Type": "application/ssml+xml",
        "X-Microsoft-OutputFormat": "audio-24khz-48kbitrate-mono-mp3",
        "User-Agent": "AYAT-Companion",
    }
    try:
        r = httpx.post(url, headers=headers, content=ssml.encode("utf-8"), timeout=timeout)
        if r.status_code != 200:
            return {"ok": False, "status": f"HTTP_{r.status_code}", "error": r.text[:240]}
        return {
            "ok": True,
            "status": "OK",
            "voice": voice,
            "audio_bytes": r.content,
            "format": "mp3",
        }
    except Exception as e:
        return {"ok": False, "status": "ERROR", "error": str(e)}

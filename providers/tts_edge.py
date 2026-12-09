"""providers/tts_edge.py — Microsoft Edge neural TTS (no API key).

Uses the public Edge read-aloud neural voices via the `edge-tts` package
(https://github.com/rany2/edge-tts). Prefer warm Indian / South-Asian
female voices so AYAT never falls straight to robotic Windows SAPI.

Created by Tarik Islam.
"""
from __future__ import annotations

import asyncio
from typing import Any

# Warm Indian / multilingual female neural voices (Microsoft Edge catalog).
EDGE_VOICES = {
    "hi-IN": "hi-IN-SwaraNeural",       # Hindi female — primary companion
    "en-IN": "en-IN-NeerjaNeural",      # Indian English female
    "ur-IN": "ur-IN-GulNeural",         # Urdu female (when listed by Edge)
    "en-US": "en-US-JennyNeural",       # soft US female fallback
}

PREFERRED = (
    "hi-IN-SwaraNeural",
    "en-IN-NeerjaNeural",
    "ur-IN-GulNeural",
    "hi-IN-MadhurNeural",
    "en-US-JennyNeural",
    "en-US-AriaNeural",
)


def pick_voice(lang_code: str = "hi-IN", preferred: str = "") -> str:
    if preferred and preferred.strip():
        return preferred.strip()
    code = (lang_code or "hi-IN").strip()
    if code in EDGE_VOICES:
        return EDGE_VOICES[code]
    if code.startswith("ur"):
        return EDGE_VOICES["ur-IN"]
    if code.startswith("en"):
        return EDGE_VOICES["en-IN"]
    return EDGE_VOICES["hi-IN"]


def is_available() -> bool:
    try:
        import edge_tts  # noqa: F401
        return True
    except Exception:
        return False


def _normalize_pitch(pitch: str) -> str:
    """edge-tts expects pitch like '+2Hz', not Azure-style '+2%'."""
    p = (pitch or "+0Hz").strip()
    if p.endswith("%"):
        try:
            n = float(p[:-1])
            # Map small percent prosody to Hz offset for natural warmth.
            hz = int(max(-20, min(20, round(n * 2))))
            return f"{hz:+d}Hz"
        except Exception:
            return "+0Hz"
    if p.endswith("Hz"):
        return p if p[0] in "+-" else f"+{p}"
    return "+0Hz"


def synthesize(
    text: str,
    *,
    lang_code: str = "hi-IN",
    voice: str = "",
    rate: str = "-4%",
    pitch: str = "+2Hz",
    timeout: float = 25.0,
) -> dict[str, Any]:
    """Return MP3 bytes from Edge neural TTS. No API key required."""
    clean = (text or "").strip()
    if not clean:
        return {"ok": False, "status": "EMPTY_TEXT", "error": "No text"}
    if not is_available():
        return {
            "ok": False,
            "status": "NOT_INSTALLED",
            "error": "edge-tts is not installed. Run: pip install edge-tts",
        }

    from core.pronunciation import apply_pronunciation

    locale = "ur-IN" if lang_code.startswith("ur") else (
        "en-IN" if lang_code.startswith("en") else "hi-IN"
    )
    speech = apply_pronunciation(clean, engine="azure_ssml", locale=locale)["pronunciation_text"]
    chosen = pick_voice(lang_code, preferred=voice)
    pitch_hz = _normalize_pitch(pitch)

    async def _run() -> bytes:
        import edge_tts

        communicate = edge_tts.Communicate(speech, chosen, rate=rate, pitch=pitch_hz)
        buf = bytearray()
        async for chunk in communicate.stream():
            if chunk.get("type") == "audio":
                buf.extend(chunk["data"])
        return bytes(buf)

    try:
        loop = asyncio.new_event_loop()
        try:
            audio = loop.run_until_complete(asyncio.wait_for(_run(), timeout=timeout))
        finally:
            loop.close()
    except Exception as exc:
        # Some Urdu voice ids may be missing on Edge — retry with Hindi neural.
        if chosen != EDGE_VOICES["hi-IN"]:
            try:
                return synthesize(
                    clean,
                    lang_code="hi-IN",
                    voice=EDGE_VOICES["hi-IN"],
                    rate=rate,
                    pitch=pitch,
                    timeout=timeout,
                )
            except Exception:
                pass
        return {"ok": False, "status": "ERROR", "error": f"{type(exc).__name__}: {str(exc)[:240]}"}

    if not audio or len(audio) < 64:
        return {"ok": False, "status": "EMPTY_AUDIO", "error": "Edge TTS returned no audio"}

    return {
        "ok": True,
        "status": "OK",
        "engine": "Microsoft Edge Neural TTS",
        "speaker": chosen,
        "audio_bytes": audio,
        "format": "mp3",
        "license_note": "Uses Edge online neural voices via edge-tts (no API key)",
    }

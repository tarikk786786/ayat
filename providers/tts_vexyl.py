"""providers/tts_vexyl.py — VEXYL-TTS WebSocket & REST Provider for AYAT.

Primary self-hosted Indian female voice engine wrapping ai4bharat/indic-parler-tts:
- Hindi / Hinglish / Indian English: Divya (hi-IN / en-IN)
- Urdu: Zainab (ur-IN)
Supports both `warm` and `default` styles plus context-aware emotional descriptions.
"""
from __future__ import annotations

import asyncio
import base64
import json
import os
import time
from typing import Any

import httpx

VEXYL_DEFAULT_URL = "http://127.0.0.1:8092"

VEXYL_SPEAKERS = {
    "hi-IN": "Divya",
    "en-IN": "Divya",
    "ur-IN": "Zainab",
}

STYLE_DESCRIPTIONS: dict[str, dict[str, str]] = {
    "calm": {
        "Divya": "Divya speaks in a gentle, calm, and soothing Indian female tone with natural conversational pacing and no background noise.",
        "Zainab": "Zainab speaks in a gentle, calm, and soothing Urdu female tone with clear pronunciation and no background noise.",
    },
    "affectionate": {
        "Divya": "Divya speaks in a sweet, warm, affectionate, and caring tone, slightly soft-paced like a close companion, very high quality.",
        "Zainab": "Zainab speaks in a sweet, warm, empathetic, and affectionate tone, slightly soft-paced for closeness, very high quality.",
    },
    "playful": {
        "Divya": "Divya speaks in a light, cheerful, playful, and smiling Indian female tone with natural conversational rhythm.",
        "Zainab": "Zainab speaks in a light, warm, playful, and friendly Urdu female tone with natural conversational rhythm.",
    },
    "reassuring": {
        "Divya": "Divya speaks in a steady, comforting, empathetic, and reassuring tone, gentle and unhurried.",
        "Zainab": "Zainab speaks in a steady, comforting, empathetic, and reassuring Urdu tone, gentle and unhurried.",
    },
    "happy": {
        "Divya": "Divya speaks in a bright, happy, warm, and expressive Indian female tone with natural energy.",
        "Zainab": "Zainab speaks in a bright, happy, warm, and expressive Urdu female tone with natural energy.",
    },
    "sad": {
        "Divya": "Divya speaks in a soft, gentle, slower, and deeply empathetic tone with quiet warmth.",
        "Zainab": "Zainab speaks in a soft, gentle, slower, and deeply empathetic Urdu tone with quiet warmth.",
    },
    "apologetic": {
        "Divya": "Divya speaks in a sincere, gentle, polite, and soft Indian female tone.",
        "Zainab": "Zainab speaks in a sincere, gentle, polite, and soft Urdu female tone.",
    },
    "professional": {
        "Divya": "Divya speaks in a clear, composed, and articulate Indian female tone with moderate speed.",
        "Zainab": "Zainab speaks in a clear, composed, and articulate Urdu female tone with moderate speed.",
    },
}


def base_url() -> str:
    return (os.getenv("VEXYL_TTS_URL") or VEXYL_DEFAULT_URL).rstrip("/")


def ws_url() -> str:
    u = base_url()
    if u.startswith("https://"):
        return "wss://" + u[8:]
    if u.startswith("http://"):
        return "ws://" + u[7:]
    return u


def _headers() -> dict[str, str]:
    key = os.getenv("VEXYL_TTS_API_KEY", "").strip()
    return {"X-API-Key": key} if key else {}


def health(timeout: float = 2.5) -> dict[str, Any]:
    """Check if a VEXYL-TTS server is reachable."""
    try:
        u = base_url()
        is_local = ("127.0.0.1" in u) or ("localhost" in u)
        r = httpx.get(f"{u}/health", headers=_headers(), timeout=timeout, trust_env=not is_local)
        if r.status_code == 200:
            return {"ok": True, "status": "ONLINE", "url": u, "detail": r.json() if r.headers.get("content-type", "").startswith("application/json") else "OK"}
        return {"ok": False, "status": f"HTTP_{r.status_code}", "url": u}
    except Exception as e:
        return {"ok": False, "status": "OFFLINE", "url": base_url(), "error": str(e)}


def build_request(
    text: str,
    *,
    lang_code: str = "hi-IN",
    style: str = "warm",
    emotion: str = "calm",
) -> dict[str, Any]:
    speaker = VEXYL_SPEAKERS.get(lang_code, "Divya")
    vexyl_style = "warm" if style in ("warm", "affectionate", "reassuring", "caring", "sad") else "default"
    emo_key = emotion if emotion in STYLE_DESCRIPTIONS else "calm"
    desc = STYLE_DESCRIPTIONS[emo_key].get(speaker, STYLE_DESCRIPTIONS["calm"]["Divya"])
    return {
        "type": "synthesize",
        "request_id": f"ayat_{int(time.time() * 1000)}",
        "text": text,
        "lang": lang_code,
        "style": vexyl_style,
        "description": desc,
        "speaker": speaker,
    }


async def _ws_synthesize(req: dict[str, Any], timeout: float = 25.0) -> dict[str, Any]:
    import websockets
    headers = _headers()
    uri = ws_url()
    is_local = ("127.0.0.1" in uri) or ("localhost" in uri)
    connect_kwargs = {
        "uri": uri,
        "additional_headers": headers,
        "open_timeout": timeout,
    }
    if not is_local:
        connect_kwargs["proxy"] = True
    async with websockets.connect(**connect_kwargs) as ws:
        await ws.send(json.dumps(req))
        raw = await asyncio.wait_for(ws.recv(), timeout=timeout)
        data = json.loads(raw)
        if data.get("type") == "audio" and data.get("audio_b64"):
            return {
                "ok": True,
                "status": "OK",
                "speaker": req["speaker"],
                "style": req["style"],
                "lang": req["lang"],
                "sample_rate": data.get("sample_rate", 44100),
                "latency_ms": data.get("latency_ms", 0),
                "cached": data.get("cached", False),
                "audio_bytes": base64.b64decode(data["audio_b64"]),
                "format": "wav",
            }
        return {"ok": False, "status": "ERROR", "error": data.get("message", "Unknown VEXYL response")}


def synthesize(
    text: str,
    *,
    lang_code: str = "hi-IN",
    style: str = "warm",
    emotion: str = "calm",
    timeout: float = 25.0,
) -> dict[str, Any]:
    """Synthesize speech via VEXYL-TTS WebSocket interface."""
    from core.text_normalizer import normalize_for_vexyl
    norm_text = normalize_for_vexyl(text, lang_code)
    if not norm_text:
        return {"ok": False, "status": "EMPTY_TEXT"}

    req = build_request(norm_text, lang_code=lang_code, style=style, emotion=emotion)
    try:
        return asyncio.run(_ws_synthesize(req, timeout=timeout))
    except Exception as e:
        return {"ok": False, "status": "OFFLINE", "error": str(e), "request": req}

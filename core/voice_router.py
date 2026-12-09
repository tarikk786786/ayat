"""core/voice_router.py — AYYAT Language-Aware Multilingual Feminine Voice Router.

Routes Hinglish/Hindi/English to Sarvam Bulbul V4 Flash (simran_enhi_companion /
ishita_enhi_companion), Indian Urdu to Microsoft Azure Neural TTS (ur-IN-GulNeural),
Hindi alternative to hi-IN-SwaraNeural, and offline fallbacks to IndicF5 (Hindi/
Bengali/Odia only — never claiming Urdu) or Piper Urdu Female / Gemini Live Aoede.
Created by Tarik Islam.
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class VoiceProfile:
    id: str
    engine: str
    voice_id: str
    languages: tuple[str, ...]
    supports_urdu: bool
    offline: bool
    notes: str


VOICE_CATALOG: tuple[VoiceProfile, ...] = (
    VoiceProfile("vexyl_divya", "VEXYL-TTS (Indic-Parler)", "Divya", ("Hinglish", "Hindi", "Indian English"), False, True, "Primary self-hosted Hindi/Hinglish female voice (warm / default)"),
    VoiceProfile("vexyl_zainab", "VEXYL-TTS (Indic-Parler)", "Zainab", ("Indian Urdu",), True, True, "Primary self-hosted Urdu female voice (warm / default)"),
    VoiceProfile("simran", "Sarvam Bulbul V4 Flash", "simran_enhi_companion", ("Hinglish", "Hindi", "Indian English"), False, False, "Cloud Hinglish companion fallback (SARVAM_API_KEY)"),
    VoiceProfile("ishita", "Sarvam Bulbul V4 Flash", "ishita_enhi_companion", ("Hinglish", "Hindi", "Indian English"), False, False, "Alternative Hinglish companion voice (API key required)"),
    VoiceProfile("gul", "Microsoft Azure Neural TTS", "ur-IN-GulNeural", ("Indian Urdu",), True, False, "Primary Indian Urdu female voice (500K chars/mo F0 free tier)"),
    VoiceProfile("swara", "Microsoft Azure Neural TTS", "hi-IN-SwaraNeural", ("Hindi", "Indian English"), False, False, "Alternative Hindi neural female voice"),
    VoiceProfile("aoede", "Gemini Live Native Audio", "Aoede", ("English", "Hindi", "Hinglish", "Urdu"), True, False, "Real-time streaming voice when Gemini Live is active"),
    VoiceProfile("indicf5", "AI4Bharat IndicF5", "indicf5", ("Hindi", "Bengali", "Odia"), False, True, "Offline MIT-licensed Indian TTS (does NOT support Urdu)"),
    VoiceProfile("piper_ur", "Piper TTS", "ur-female-armanmunir / aegis", ("Urdu",), True, True, "Offline Urdu female fallback (verify per-voice licence)"),
)

_DEVANAGARI_RE = re.compile(r"[\u0900-\u097F]")
_ARABIC_URDU_RE = re.compile(r"[\u0600-\u06FF]")
_URDU_ROMAN_CUES = (
    "shukriya", "khuda hafiz", "allah hafiz", "assalam", "assalamu", "alaikum",
    "inshaallah", "mashallah", "subhanallah", "jazakallah", "ramadan", "mubarak",
    "mohabbat", "kya haal", "theek hoon", "duaa", "dua",
)
_HINGLISH_CUES = (
    "haan", "nahi", "kya", "kaise", "kyun", "mera", "meri", "tum", "aap",
    "accha", "theek", "karo", "batao", "yaar", "bhai", "dost", "aaj", "aur",
    "kar", "rahe", "hain", "hoon", "hai", "hum", "thoda", "bhi", "mat", "sab",
    "mein", "yeh", "woh", "kuch", "bohot", "bahut", "chalo", "fikar", "aaram",
    "mujhe", "tumhara", "ho", "ji",
)


def detect_language(text: str) -> str:
    """Detect script / code-switched language: Urdu, Hindi, Hinglish, or Indian English."""
    t = (text or "").strip()
    if not t:
        return "Hinglish"
    if _ARABIC_URDU_RE.search(t):
        return "Indian Urdu"
    if _DEVANAGARI_RE.search(t):
        return "Hindi"
    tl = t.lower()
    words = set(re.findall(r"[a-z']+", tl))
    if any(w in tl for w in _URDU_ROMAN_CUES if " " in w) or any(w in words for w in _URDU_ROMAN_CUES if " " not in w):
        return "Indian Urdu"
    if any(w in words for w in _HINGLISH_CUES):
        return "Hinglish"
    return "Indian English"


def route_voice(text: str, preferred_id: str | None = None) -> dict[str, Any]:
    """Select the appropriate voice engine for the detected language & available credentials."""
    lang = detect_language(text)
    if lang not in ("Hinglish", "Indian Urdu"):
        return {
            "detected_language": lang,
            "supported_spoken_language": False,
            "engine": "unsupported",
            "voice_id": "",
            "supports_urdu": False,
            "offline": False,
            "status": "UNSUPPORTED_SPOKEN_LANGUAGE",
            "notes": "AYAT voice interaction supports Hinglish and Urdu only; no fallback voice was selected.",
        }
    has_sarvam = bool(os.getenv("SARVAM_API_KEY"))
    has_azure = bool(os.getenv("AZURE_SPEECH_KEY") and os.getenv("AZURE_SPEECH_REGION"))
    vexyl_url = os.getenv("VEXYL_TTS_URL", "").strip()
    if vexyl_url:
        try:
            from providers.tts_vexyl import health as vexyl_health
            vexyl_ok = vexyl_health(timeout=0.6)["ok"]
        except Exception:
            vexyl_ok = False
    else:
        vexyl_ok = False

    preferred_vexyl_matches_language = (
        (lang == "Indian Urdu" and preferred_id == "vexyl_zainab") or
        (lang == "Hinglish" and preferred_id == "vexyl_divya")
    )
    if vexyl_ok or preferred_vexyl_matches_language:
        pid = "vexyl_zainab" if lang == "Indian Urdu" else "vexyl_divya"
        chosen = next(v for v in VOICE_CATALOG if v.id == pid)
        status = "VEXYL READY" if vexyl_ok else "VEXYL OFFLINE (Start vexyl-tts server on port 8092)"
    elif lang == "Indian Urdu":
        if has_azure:
            chosen = next(v for v in VOICE_CATALOG if v.id == "gul")
            status = "AZURE READY"
        else:
            chosen = next(v for v in VOICE_CATALOG if v.id == "aoede")
            status = "FALLBACK (Set AZURE_SPEECH_KEY + AZURE_SPEECH_REGION for ur-IN-GulNeural)"
    elif lang in ("Hinglish", "Hindi", "Indian English"):
        if has_sarvam:
            pid = preferred_id if preferred_id in ("simran", "ishita") else "simran"
            chosen = next(v for v in VOICE_CATALOG if v.id == pid)
            status = "SARVAM READY"
        elif has_azure and lang == "Hindi":
            chosen = next(v for v in VOICE_CATALOG if v.id == "swara")
            status = "AZURE READY"
        else:
            chosen = next(v for v in VOICE_CATALOG if v.id == "aoede")
            status = "FALLBACK (Set SARVAM_API_KEY for simran_enhi_companion)"
    else:
        chosen = next(v for v in VOICE_CATALOG if v.id == "aoede")
        status = "FALLBACK"

    return {
        "detected_language": lang,
        "supported_spoken_language": True,
        "engine": chosen.engine,
        "voice_id": chosen.voice_id,
        "supports_urdu": chosen.supports_urdu,
        "offline": chosen.offline,
        "status": status,
        "notes": chosen.notes,
    }


_EMOTION_PROSODY: dict[str, dict[str, Any]] = {
    "affectionate": {"pace": 0.92, "pitch": 0.06, "rate_pct": "-6%", "pitch_pct": "+3%"},
    "happy": {"pace": 1.05, "pitch": 0.10, "rate_pct": "+4%", "pitch_pct": "+5%"},
    "playful": {"pace": 1.04, "pitch": 0.08, "rate_pct": "+3%", "pitch_pct": "+4%"},
    "caring": {"pace": 0.93, "pitch": 0.03, "rate_pct": "-5%", "pitch_pct": "+1%"},
    "sad": {"pace": 0.86, "pitch": -0.05, "rate_pct": "-10%", "pitch_pct": "-3%"},
    "curious": {"pace": 1.00, "pitch": 0.07, "rate_pct": "0%", "pitch_pct": "+4%"},
    "serious": {"pace": 0.96, "pitch": -0.02, "rate_pct": "-2%", "pitch_pct": "0%"},
    "normal": {"pace": 0.98, "pitch": 0.02, "rate_pct": "-2%", "pitch_pct": "+1%"},
}


def emotion_prosody(emotion: str = "normal") -> dict[str, Any]:
    """Return prosody settings (pace/pitch) without exaggerated acting."""
    em = (emotion or "normal").strip().lower()
    return dict(_EMOTION_PROSODY.get(em, _EMOTION_PROSODY["normal"]))


def split_phrase_boundaries(text: str, max_chars: int = 240) -> list[str]:
    """Split long text on natural sentence/phrase boundaries rather than mid-clause."""
    t = " ".join((text or "").split())
    if not t:
        return []
    if len(t) <= max_chars:
        return [t]
    parts = re.split(r"(?<=[.!?।؟])\s+", t)
    chunks: list[str] = []
    cur = ""
    for p in parts:
        if len(cur) + len(p) + 1 <= max_chars:
            cur = f"{cur} {p}".strip()
        else:
            if cur:
                chunks.append(cur)
            cur = p
    if cur:
        chunks.append(cur)
    return chunks


def prepare_speech_payload(text: str, emotion: str = "normal", preferred_id: str | None = None) -> dict[str, Any]:
    """Build structured pronunciation + routing payload without mutating display_text."""
    from core.pronunciation import apply_pronunciation
    route = route_voice(text, preferred_id=preferred_id)
    lang = route["detected_language"]
    locale = "ur-IN" if lang == "Indian Urdu" else ("en-IN" if lang == "Indian English" else "hi-IN")
    engine = "vexyl" if route["engine"].startswith("VEXYL") else ("azure_ssml" if route["engine"].startswith("Microsoft") else "sarvam")
    pron = apply_pronunciation(text, engine=engine, locale=locale)
    return {**pron, "route": route, "prosody": emotion_prosody(emotion)}


def synthesize_speech(text: str, emotion: str = "normal", preferred_id: str | None = None) -> dict[str, Any]:
    """Route and synthesize speech via Sarvam -> Azure -> graceful fallback."""
    route = route_voice(text, preferred_id=preferred_id)
    pros = emotion_prosody(emotion)
    chunks = split_phrase_boundaries(text)
    if not chunks:
        return {"ok": False, "status": "EMPTY_TEXT", "route": route}

    if route["engine"].startswith("VEXYL-TTS"):
        from providers.tts_vexyl import synthesize as vexyl_synth
        lang_code = "ur-IN" if route["voice_id"] == "Zainab" else "hi-IN"
        style = "warm" if emotion in ("affectionate", "calm", "reassuring", "caring", "sad", "playful") else "default"
        res = vexyl_synth(chunks[0], lang_code=lang_code, style=style, emotion=emotion)
        res["route"] = route
        res["chunks"] = len(chunks)
        return res

    if route["engine"].startswith("Sarvam"):
        from providers.tts_sarvam import synthesize as sarvam_synth
        res = sarvam_synth(chunks[0], speaker=route["voice_id"], pace=pros["pace"], pitch=pros["pitch"])
        res["route"] = route
        res["chunks"] = len(chunks)
        return res

    if route["engine"].startswith("Microsoft Azure"):
        from providers.tts_azure import synthesize as azure_synth
        res = azure_synth(chunks[0], voice=route["voice_id"], rate=pros["rate_pct"], pitch=pros["pitch_pct"])
        res["route"] = route
        res["chunks"] = len(chunks)
        return res

    return {
        "ok": False,
        "status": route["status"],
        "route": route,
        "chunks": len(chunks),
        "prosody": pros,
    }


EXCLUDED_VOICE_MODELS: tuple[dict[str, str], ...] = (
    {
        "id": "bodhan-ai/indic-speak",
        "reason": "Indic Open Model License prohibits AI companion / romantic / emotional-dependency apps; 6.6 GB weight",
    },
    {
        "id": "bodhan-ai/indic-transcribe-flex",
        "reason": "Same Indic Open Model License restriction against AI companion personas",
    },
)


def get_local_voice_stack_status() -> dict[str, Any]:
    """Report actual availability of local Hinglish / Urdu voice components."""
    import importlib.util

    def _has(pkg: str) -> bool:
        return importlib.util.find_spec(pkg) is not None

    return {
        "primary_tts": {"engine": "VEXYL-TTS", "hinglish": "Divya (hi-IN)", "urdu": "Zainab", "styles": ["warm", "default"]},
        "supported_spoken_languages": ["Hinglish", "Urdu"],
        "alternative_tts": {"id": "ai4bharat/indic-parler-tts", "license": "Apache-2.0", "installed": _has("parler_tts")},
        "asr": {
            "whisper_large_v3_turbo": {"license": "MIT", "installed": _has("whisper")},
            "faster_whisper_small": {"license": "MIT", "installed": _has("faster_whisper")},
        },
        "vad": {"silero_vad": {"license": "MIT", "installed": _has("silero_vad")}},
        "excluded_models": list(EXCLUDED_VOICE_MODELS),
    }

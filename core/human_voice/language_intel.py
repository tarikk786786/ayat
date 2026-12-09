"""Indian language intelligence for AYAT voice turns.

Extends heuristic detection used by voice_router. Does not invent ASR language
coverage. Odia/Urdu/Hinglish cues improve routing honesty; dedicated models
remain optional adapters.
"""
from __future__ import annotations

import re
from typing import Any

from core.voice_router import detect_language as _base_detect

_DEVANAGARI = re.compile(r"[\u0900-\u097F]")
_ARABIC_URDU = re.compile(r"[\u0600-\u06FF]")
_ODIA_SCRIPT = re.compile(r"[\u0B00-\u0B7F]")
_BENGALI = re.compile(r"[\u0980-\u09FF]")
_TAMIL = re.compile(r"[\u0B80-\u0BFF]")
_TELUGU = re.compile(r"[\u0C00-\u0C7F]")
_KANNADA = re.compile(r"[\u0C80-\u0CFF]")
_MALAYALAM = re.compile(r"[\u0D00-\u0D7F]")
_GURMUKHI = re.compile(r"[\u0A00-\u0A7F]")
_GUJARATI = re.compile(r"[\u0A80-\u0AFF]")

_ODIA_ROMAN = (
    "achhi", "achi", "kariba", "karibi", "kichi", "kemiti", "kahinki",
    "bhai", "nahin", "nahi re", "thik achhi", "aaji", "kali", "asuchi",
)
_HINGLISH = (
    "haan", "nahi", "kya", "kaise", "yaar", "accha", "theek", "bahut",
    "bohot", "chalo", "batao", "samajh", "thoda",
)
_URDU_ROMAN = (
    "shukriya", "assalam", "khuda", "inshaallah", "mohabbat", "theek hoon",
)


def detect_script(text: str) -> str:
    t = text or ""
    if _ODIA_SCRIPT.search(t):
        return "Odia"
    if _ARABIC_URDU.search(t):
        return "Arabic-Urdu"
    if _DEVANAGARI.search(t):
        return "Devanagari"
    if _BENGALI.search(t):
        return "Bengali"
    if _TAMIL.search(t):
        return "Tamil"
    if _TELUGU.search(t):
        return "Telugu"
    if _KANNADA.search(t):
        return "Kannada"
    if _MALAYALAM.search(t):
        return "Malayalam"
    if _GURMUKHI.search(t):
        return "Gurmukhi"
    if _GUJARATI.search(t):
        return "Gujarati"
    if re.search(r"[A-Za-z]", t):
        return "Latin"
    return "Unknown"


def analyze_language(text: str) -> dict[str, Any]:
    """Return language, script, code-switch hints, and confidence (heuristic)."""
    t = (text or "").strip()
    script = detect_script(t)
    base = _base_detect(t)
    tl = t.lower()
    words = set(re.findall(r"[a-z']+", tl))

    code_switch = False
    language = base
    cues: list[str] = []

    if script == "Odia" or any(c in tl for c in _ODIA_ROMAN if " " in c) or any(c in words for c in _ODIA_ROMAN if " " not in c):
        # Mixed Hindi/Odia/English is common; mark Odia involvement honestly.
        if base in ("Hinglish", "Hindi", "Indian English") or script == "Odia":
            language = "Odia-Hinglish" if (any(w in words for w in _HINGLISH) or script == "Latin") else "Odia"
            cues.append("odia_cues")
            code_switch = True

    if script == "Devanagari" and any(w in words for w in _HINGLISH):
        code_switch = True
        cues.append("hinglish_roman_with_devanagari")

    if any(w in words for w in _URDU_ROMAN) and any(w in words for w in _HINGLISH):
        code_switch = True
        cues.append("urdu_hinglish_mix")

    if script == "Latin" and any(w in words for w in _HINGLISH) and any(w in words for w in ("the", "and", "please", "today")):
        code_switch = True
        language = "Hinglish"
        cues.append("english_hinglish_mix")

    # Confidence is heuristic only — never model LID certainty.
    if script in ("Odia", "Arabic-Urdu", "Devanagari") and not code_switch:
        confidence = 0.82
    elif cues:
        confidence = 0.62
    elif t:
        confidence = 0.55
    else:
        confidence = 0.0

    # TTS routing still uses the closest catalog language.
    route_language = {
        "Odia": "Hindi",  # IndicF5/VEXYL path until dedicated Odia voice is verified
        "Odia-Hinglish": "Hinglish",
    }.get(language, language if language in ("Hinglish", "Hindi", "Indian Urdu", "Indian English") else base)

    return {
        "language": language,
        "route_language": route_language,
        "script": script,
        "code_switching": code_switch,
        "cues": cues,
        "confidence": round(confidence, 2),
        "method": "heuristic",
        "note": "Heuristic language intelligence — not a neural LID model.",
    }

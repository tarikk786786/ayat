"""core/text_normalizer.py — Hinglish, Roman Hindi, Devanagari & Urdu Normalizer for VEXYL-TTS.

Carefully converts common Roman Hindi conversational words into natural Devanagari
when synthesizing with hi-IN (Divya), while preserving English words, numbers,
and technical names untouched. Leaves Urdu script intact for ur-IN (Zainab).
"""
from __future__ import annotations

import re

_ROMAN_TO_DEVANAGARI: dict[str, str] = {
    "namaste": "नमस्ते",
    "haan": "हाँ",
    "nahi": "नहीं",
    "nahin": "नहीं",
    "kya": "क्या",
    "kaise": "कैसे",
    "kaisa": "कैसा",
    "kaisi": "कैसी",
    "kyun": "क्यूँ",
    "mera": "मेरा",
    "meri": "मेरी",
    "mere": "मेरे",
    "tum": "तुम",
    "tumhara": "तुम्हारा",
    "tumhari": "तुम्हारी",
    "aap": "आप",
    "aapka": "आपका",
    "aapki": "आपकी",
    "main": "मैं",
    "hum": "हम",
    "accha": "अच्छा",
    "achha": "अच्छा",
    "theek": "ठीक",
    "thik": "ठीक",
    "karo": "करो",
    "karna": "करना",
    "karte": "करते",
    "batao": "बताओ",
    "yaar": "यार",
    "aaj": "आज",
    "kal": "कल",
    "aur": "और",
    "hai": "है",
    "hain": "हैं",
    "hoon": "हूँ",
    "ho": "हो",
    "thoda": "थोड़ा",
    "thodi": "थोड़ी",
    "bohot": "बहुत",
    "bahut": "बहुत",
    "khush": "खुश",
    "khushi": "खुशी",
    "udaas": "उदास",
    "fikar": "फ़िकर",
    "aaram": "आराम",
    "paani": "पानी",
    "dil": "दिल",
    "saath": "साथ",
    "chalo": "चलो",
    "sab": "सब",
    "kuch": "कुछ",
    "kaam": "काम",
    "mehnat": "मेहनत",
    "dekh": "देख",
    "kar": "कर",
    "mat": "मत",
    "bhi": "भी",
    "mein": "में",
    "yeh": "यह",
    "woh": "वह",
    "ji": "जी",
    "din": "दिन",
    "raat": "रात",
    "subah": "सुबह",
    "shaam": "शाम",
}

_TOKEN_RE = re.compile(r"([A-Za-z']+)|([^A-Za-z']+)")


def normalize_hinglish_to_devanagari(text: str) -> str:
    """Convert known Roman Hindi tokens to Devanagari while preserving English & tech words."""
    if not text:
        return ""
    out: list[str] = []
    for m in _TOKEN_RE.finditer(text):
        word = m.group(1)
        if word is None:
            out.append(m.group(2))
            continue
        # Preserve ALL-CAPS acronyms (API, CPU, GPU, RAM, TTS, UI, AYAT) and mixed-case tech names
        if word.isupper() or (any(c.isupper() for c in word[1:])):
            out.append(word)
            continue
        mapped = _ROMAN_TO_DEVANAGARI.get(word.lower())
        out.append(mapped if mapped is not None else word)
    return "".join(out)


def normalize_for_vexyl(text: str, lang_code: str) -> str:
    """Normalize text according to target VEXYL language code with name pronunciation."""
    t = " ".join((text or "").split())
    if not t:
        return ""
    from core.pronunciation import apply_pronunciation
    t = apply_pronunciation(t, engine="vexyl", locale=lang_code)["pronunciation_text"]
    if lang_code == "hi-IN":
        return normalize_hinglish_to_devanagari(t)
    return t

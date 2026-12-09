"""Prosody / delivery control for AYAT expressive speech."""
from __future__ import annotations

from typing import Any

from core.voice_router import emotion_prosody

# Maps conversational need / expression style → TTS-facing emotion key.
_STYLE_TO_PROSODY = {
    "cheerful_energetic": "happy",
    "soft_patient_reassuring": "sad",
    "calm_direct_understanding": "serious",
    "playful_humorous": "playful",
    "simple_clear_supportive": "curious",
    "gentle_slower_shorter": "caring",
    "warm_sweet_affectionate": "affectionate",
    "intelligent_structured_confident": "serious",
    "mature_respectful_focused": "serious",
    "warm_attentive": "normal",
}

EXPRESSION_VOCABULARY: tuple[str, ...] = (
    "sweet", "soft", "gentle", "warm",
    "caring", "affectionate", "comforting",
    "cheerful", "excited", "energetic",
    "playful", "teasing", "humorous",
    "calm", "peaceful", "relaxed",
    "confident", "mature", "professional",
    "serious", "focused", "thoughtful",
    "sad", "sympathetic", "reassuring",
    "curious", "surprised", "interested",
    "whisper_like",
)


def resolve_prosody(
    *,
    expression_style: str = "",
    voice_style: str = "",
    emotion: str = "",
    speed: float = 1.0,
) -> dict[str, Any]:
    key = (
        _STYLE_TO_PROSODY.get(expression_style)
        or (voice_style if voice_style in ("affectionate", "happy", "playful", "caring", "sad", "curious", "serious", "normal") else None)
        or (emotion if emotion else "normal")
    )
    pros = emotion_prosody(str(key))
    # Apply user speed preference on top of emotion pace.
    pace = float(pros.get("pace") or 1.0) * max(0.7, min(1.3, float(speed or 1.0)))
    pros = {**pros, "pace": round(pace, 3), "speed": round(float(speed or 1.0), 3)}
    return {
        "prosody_key": key,
        "expression_style": expression_style or "warm_attentive",
        "vocabulary_supported": list(EXPRESSION_VOCABULARY),
        "controls": pros,
        "note": "Individual TTS engines may not expose every style as a native control.",
    }

"""Layered emotion intelligence for AYAT.

Layers:
  1) category cues (text keywords via emotion_engine)
  2) intensity
  3) conversational intention (listen / advise / explain / companion)
  4) voice expression plan (prosody + avatar style)

Vocal neural models (Emotion2Vec+, SenseVoice) are adapters only and are never
treated as ground truth about a person's inner state — especially not for
Hindi / Urdu / Odia.
"""
from __future__ import annotations

from typing import Any

from core.emotion_engine import EMOTION_CATEGORIES, get_emotion_engine

# Expanded candidate taxonomy (cues, not facts).
CANDIDATE_TAXONOMY: dict[str, tuple[str, ...]] = {
    "positive": ("happy", "joyful", "excited", "amused", "delighted", "happiness", "joy", "excitement", "amusement"),
    "affection": ("loving", "affectionate", "caring", "grateful", "appreciative", "affection", "love", "gratitude"),
    "calm": ("peaceful", "relaxed", "content", "relieved", "calm", "serenity", "contentment", "relief", "sukoon"),
    "sadness": ("sad", "lonely", "disappointed", "heartbroken", "nostalgic", "sadness", "loneliness", "disappointment", "grief"),
    "anger": ("angry", "irritated", "frustrated", "annoyed", "anger", "frustration"),
    "fear": ("afraid", "nervous", "anxious", "worried", "uncertain", "fear", "anxiety"),
    "social": ("shy", "embarrassed", "proud", "jealous", "guilty", "embarrassment", "pride", "guilt", "shame"),
    "cognitive": ("curious", "confused", "surprised", "interested", "thoughtful", "curiosity", "confusion"),
    "energy": ("tired", "sleepy", "bored", "energetic", "overwhelmed", "exhaustion", "boredom", "stress"),
    "mixed": ("mixed feelings", "bittersweetness", "conflicting feelings", "nostalgia"),
    "islamic": ("sukoon", "shukr", "sabr", "haya", "rahmah"),
}

_NEED_STYLE = {
    "excited": "cheerful_energetic",
    "excitement": "cheerful_energetic",
    "happy": "cheerful_energetic",
    "sad": "soft_patient_reassuring",
    "sadness": "soft_patient_reassuring",
    "loneliness": "soft_patient_reassuring",
    "frustrated": "calm_direct_understanding",
    "frustration": "calm_direct_understanding",
    "anger": "calm_direct_understanding",
    "playful": "playful_humorous",
    "amusement": "playful_humorous",
    "confused": "simple_clear_supportive",
    "confusion": "simple_clear_supportive",
    "tired": "gentle_slower_shorter",
    "exhaustion": "gentle_slower_shorter",
    "overwhelm": "gentle_slower_shorter",
    "affection": "warm_sweet_affectionate",
    "love": "warm_sweet_affectionate",
    "curiosity": "intelligent_structured_confident",
    "serious": "mature_respectful_focused",
}


def _map_taxonomy_bucket(primary: str) -> str:
    p = (primary or "").lower()
    for bucket, labels in CANDIDATE_TAXONOMY.items():
        if p in labels:
            return bucket
    for cat, vals in EMOTION_CATEGORIES.items():
        if p in vals:
            return cat
    return "cognitive"


def _intention(mode: str, primary: str, text: str) -> str:
    tl = (text or "").lower()
    if mode == "listening" or any(x in tl for x in ("just listen", "bas suno", "don't fix", "vent")):
        return "be_heard"
    if mode == "solution" or any(x in tl for x in ("how do i", "explain", "kaise", "help me", "fix")):
        return "help_or_explain"
    if primary in ("curiosity", "confused", "confusion"):
        return "information"
    if primary in ("affection", "love", "gratitude"):
        return "companionship"
    return "balanced_support"


def analyze_emotion_layers(
    text: str,
    *,
    audio_rms: float = 0.0,
    vocal_cues: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Combine text assessment with optional vocal cue placeholders."""
    eng = get_emotion_engine()
    assessment = eng.analyze(text)
    plan = eng.build_response_plan(text, audio_rms=audio_rms)
    primary = assessment.primary_emotion
    bucket = _map_taxonomy_bucket(primary)
    intention = _intention(assessment.mode, primary, text)
    expression = _NEED_STYLE.get(primary, _NEED_STYLE.get(bucket, "warm_attentive"))

    vocal = vocal_cues or {
        "available": False,
        "source": None,
        "note": "No vocal emotion model active. SenseVoice/Emotion2Vec are deferred adapters.",
    }

    return {
        "primary_emotion": primary,
        "emotion": primary,  # alias for older callers that expected "emotion"
        "taxonomy_bucket": bucket,
        "secondary_emotions": assessment.secondary_emotions,
        "intensity": assessment.intensity,
        "confidence": assessment.confidence,
        "uncertain": False if assessment.user_corrected else bool(assessment.uncertain or assessment.confidence < 0.7),
        "intention": intention,
        "mode": assessment.mode,
        "suggested_tone": assessment.suggested_tone,
        "expression_style": expression,
        "voice_style": plan.get("voice_style", "calm"),
        "gesture": plan.get("gesture", "calm_breathing"),
        "facial_expression": plan.get("facial_expression"),
        "vocal_cues": vocal,
        "honesty": (
            "Candidate conversational cues from text (and optional audio). "
            "Not a claim about the user's true inner feelings."
        ),
        "assessment": assessment.to_dict(),
    }

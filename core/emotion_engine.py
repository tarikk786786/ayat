"""core/emotion_engine.py — AYYAT / AYAT Human Emotion Intelligence & Behaviour Engine.

Supports:
- Multi-emotion detection across Positive, Difficult, Social, Complex, and Islamic
  emotional expressions (sukoon, shukr, sabr, haya, rahmah), extensible via config/emotions.json.
- Speech energy/cadence signal analysis (explicitly marked uncertain).
- Unified Emotional Response Plan shared by spoken voice style, facial expression,
  head/hand gesture, and timing.
- User correction & persistent preferences; never claims inner truth from face/voice.
Created by Tarik Islam.
"""
from __future__ import annotations

import datetime
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from core.paths import data_dir

BASE_DIR = data_dir()
CUSTOM_EMOTIONS_FILE = BASE_DIR / "config" / "emotions.json"

EMOTION_CATEGORIES: dict[str, tuple[str, ...]] = {
    "positive": (
        "happiness", "joy", "excitement", "amusement", "affection", "love",
        "gratitude", "hope", "confidence", "pride", "inspiration", "curiosity",
        "satisfaction", "relief", "serenity", "contentment",
    ),
    "difficult": (
        "sadness", "grief", "loneliness", "fear", "anxiety", "frustration",
        "anger", "disappointment", "guilt", "shame", "jealousy", "insecurity",
        "regret", "helplessness", "stress", "embarrassment", "confusion",
        "boredom", "exhaustion",
    ),
    "social": (
        "empathy", "compassion", "sympathy", "trust", "belonging",
        "admiration", "respect", "forgiveness", "connection", "appreciation",
    ),
    "complex": (
        "mixed feelings", "nostalgia", "bittersweetness", "uncertainty",
        "anticipation", "overwhelm", "vulnerability", "emotional numbness",
        "conflicting feelings", "apology",
    ),
    "islamic": (
        "sukoon", "shukr", "sabr", "haya", "rahmah",
    ),
}

EXPRESSION_PRESETS: dict[str, dict[str, Any]] = {
    "joy": {"voice_style": "happy", "gesture": "gentle_smile_nod", "brow": 0.18, "lids": 1.04},
    "happiness": {"voice_style": "happy", "gesture": "gentle_smile_nod", "brow": 0.16, "lids": 1.04},
    "affection": {"voice_style": "affectionate", "gesture": "warm_head_tilt", "brow": 0.12, "lids": 1.02},
    "love": {"voice_style": "affectionate", "gesture": "warm_head_tilt", "brow": 0.12, "lids": 1.02},
    "caring": {"voice_style": "reassuring", "gesture": "attentive_lean", "brow": 0.04, "lids": 0.96},
    "empathy": {"voice_style": "reassuring", "gesture": "attentive_lean", "brow": -0.06, "lids": 0.90},
    "excitement": {"voice_style": "happy", "gesture": "bright_nod", "brow": 0.22, "lids": 1.06},
    "playful": {"voice_style": "playful", "gesture": "playful_tilt", "brow": 0.16, "lids": 1.04},
    "curiosity": {"voice_style": "curious", "gesture": "curious_tilt", "brow": 0.24, "lids": 1.08},
    "sadness": {"voice_style": "sad", "gesture": "soft_stillness", "brow": -0.10, "lids": 0.86},
    "concern": {"voice_style": "reassuring", "gesture": "attentive_lean", "brow": -0.08, "lids": 0.92},
    "apology": {"voice_style": "apologetic", "gesture": "respectful_bow", "brow": -0.04, "lids": 0.90},
    "calm": {"voice_style": "calm", "gesture": "calm_breathing", "brow": 0.0, "lids": 1.0},
    "neutral": {"voice_style": "calm", "gesture": "calm_breathing", "brow": 0.0, "lids": 1.0},
    "focused": {"voice_style": "serious", "gesture": "attentive_lean", "brow": -0.02, "lids": 0.98},
    "empathetic": {"voice_style": "reassuring", "gesture": "attentive_lean", "brow": -0.06, "lids": 0.92},
    "excited": {"voice_style": "happy", "gesture": "bright_nod", "brow": 0.22, "lids": 1.06},
    "curious": {"voice_style": "curious", "gesture": "curious_tilt", "brow": 0.24, "lids": 1.08},
    "happy": {"voice_style": "happy", "gesture": "gentle_smile_nod", "brow": 0.16, "lids": 1.04},
    "concerned": {"voice_style": "reassuring", "gesture": "attentive_lean", "brow": -0.08, "lids": 0.92},
    "sukoon": {"voice_style": "calm", "gesture": "serene_stillness", "brow": 0.02, "lids": 0.96},
    "shukr": {"voice_style": "affectionate", "gesture": "grateful_nod", "brow": 0.12, "lids": 1.00},
    "sabr": {"voice_style": "reassuring", "gesture": "steady_nod", "brow": 0.0, "lids": 0.96},
    "haya": {"voice_style": "calm", "gesture": "modest_gaze", "brow": 0.0, "lids": 0.92},
    "rahmah": {"voice_style": "affectionate", "gesture": "warm_head_tilt", "brow": 0.06, "lids": 0.98},
    "salaam_greeting": {"voice_style": "affectionate", "gesture": "salaam_hand_heart", "brow": 0.14, "lids": 1.02},
    "namaste_greeting": {"voice_style": "calm", "gesture": "namaste_anjali", "brow": 0.10, "lids": 0.98},
}

_KEYWORDS: dict[str, tuple[str, ...]] = {
    "sadness": ("sad", "udaas", "dukhi", "cry", "rona", "heartbroken", "low"),
    "grief": ("lost someone", "passed away", "grief", "mourning", "inna lillahi"),
    "loneliness": ("lonely", "akela", "akeli", "alone", "nobody cares"),
    "anxiety": ("anxious", "worried", "nervous", "ghabrahat", "panic", "tension"),
    "stress": ("stressed", "overwhelmed", "pressure", "thak gaya", "exhausted"),
    "frustration": ("frustrated", "annoyed", "irritated", "tang aa", "not working"),
    "anger": ("angry", "gussa", "furious", "mad at"),
    "gratitude": ("grateful", "thankful", "shukriya", "thanks"),
    "shukr": ("shukr", "alhamdulillah", "blessed"),
    "sabr": ("sabr", "patience", "endure", "holding on"),
    "sukoon": ("sukoon", "peace", "sakoon", "tranquil"),
    "rahmah": ("rahmah", "mercy", "kindness"),
    "happiness": ("happy", "khush", "great", "awesome", "mazaa", "wonderful"),
    "excitement": ("excited", "can't wait", "thrilled", "josh"),
    "affection": ("love", "pyaar", "miss you", "care", "sweet", "jaan"),
    "hope": ("hope", "umeed", "inshaallah", "dua", "wish"),
    "curiosity": ("curious", "wonder", "how does", "kaise kaam"),
    "confusion": ("confused", "samajh nahi", "stuck", "unsure"),
    "overwhelm": ("too much", "overwhelmed", "everything at once", "can't handle"),
    "apology": ("sorry", "maaf", "apologize", "my fault"),
}

_LISTENING_CUES = (
    "just listen", "vent", "needed to share", "sun lo", "bas suno",
    "don't fix", "i feel so", "feeling really",
)
_SOLUTION_CUES = (
    "how do i", "fix", "solve", "help me", "what should i", "kaise", "batao", "build", "debug",
)


def load_emotion_library() -> dict[str, dict[str, Any]]:
    lib = {k: dict(v) for k, v in EXPRESSION_PRESETS.items()}
    if CUSTOM_EMOTIONS_FILE.exists():
        try:
            custom = json.loads(CUSTOM_EMOTIONS_FILE.read_text(encoding="utf-8"))
            if isinstance(custom, dict):
                for k, v in custom.items():
                    if isinstance(v, dict):
                        lib[k.lower()] = v
        except Exception:
            pass
    return lib


@dataclass
class EmotionAssessment:
    primary_emotion: str
    category: str
    confidence: float
    uncertain: bool
    mode: str  # "listening" | "solution" | "balanced"
    suggested_tone: str
    secondary_emotions: list[str] = field(default_factory=list)
    intensity: float = 0.5
    timestamp: str = field(default_factory=lambda: datetime.datetime.now().isoformat(timespec="seconds"))
    user_corrected: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "primary_emotion": self.primary_emotion,
            "secondary_emotions": self.secondary_emotions,
            "category": self.category,
            "confidence": round(self.confidence, 2),
            "intensity": round(self.intensity, 2),
            "uncertain": self.uncertain,
            "mode": self.mode,
            "suggested_tone": self.suggested_tone,
            "timestamp": self.timestamp,
            "user_corrected": self.user_corrected,
        }


class EmotionalIntelligenceEngine:
    """Tracks multi-emotion context & builds unified response plans."""

    def __init__(self) -> None:
        self.current = EmotionAssessment(
            primary_emotion="calm",
            category="positive",
            confidence=0.5,
            uncertain=True,
            mode="balanced",
            suggested_tone="warm, gentle, attentive",
        )
        self.history: list[EmotionAssessment] = []

    def analyze(self, text: str) -> EmotionAssessment:
        t = (text or "").strip().lower()
        scores: dict[str, int] = {}
        for emo, words in _KEYWORDS.items():
            hit = sum(1 for w in words if w in t)
            if hit:
                scores[emo] = hit

        if not scores:
            primary = "calm"
            secondary: list[str] = []
            cat = "positive"
            conf = 0.35
            intensity = 0.3
            uncertain = True
        else:
            ranked = sorted(scores.keys(), key=lambda k: scores[k], reverse=True)
            primary = ranked[0]
            secondary = ranked[1:3]
            cat = next((c for c, vals in EMOTION_CATEGORIES.items() if primary in vals), "complex")
            conf = min(0.88, 0.45 + 0.15 * scores[primary])
            intensity = min(1.0, 0.4 + 0.2 * scores[primary])
            uncertain = conf < 0.70

        if any(c in t for c in _LISTENING_CUES):
            mode = "listening"
        elif any(c in t for c in _SOLUTION_CUES):
            mode = "solution"
        elif cat == "difficult":
            mode = "listening"
        else:
            mode = "balanced"

        tone_map = {
            "difficult": "gentle, patient, empathetic (Rifq & Rahmah), no unsolicited lecturing",
            "positive": "warm, joyful, appreciative (Shukr)",
            "social": "respectful, sincere, warm (Adab & Ihsan)",
            "islamic": "peaceful, respectful, grounded (Sukoon & Rahmah)",
            "complex": "calm, reflective, unhurried, asking gentle clarifying questions",
        }
        assessment = EmotionAssessment(
            primary_emotion=primary,
            category=cat,
            confidence=conf,
            uncertain=uncertain,
            mode=mode,
            suggested_tone=tone_map.get(cat, "warm and attentive"),
            secondary_emotions=secondary,
            intensity=intensity,
        )
        self.current = assessment
        self.history.append(assessment)
        if len(self.history) > 50:
            self.history = self.history[-50:]
        return assessment

    def build_response_plan(self, text: str, audio_rms: float = 0.0) -> dict[str, Any]:
        """Generate one shared response plan for voice style, avatar expression, gesture & timing."""
        a = self.analyze(text)
        lib = load_emotion_library()
        preset = lib.get(a.primary_emotion, lib["calm"])
        return {
            "assessment": a.to_dict(),
            "voice_style": preset.get("voice_style", "calm"),
            "gesture": preset.get("gesture", "calm_breathing"),
            "facial_expression": {
                "emotion": a.primary_emotion,
                "brow": preset.get("brow", 0.0),
                "lids": preset.get("lids", 1.0),
            },
            "audio_rms": round(float(audio_rms), 4),
            "timing_ms": 320,
        }

    def apply_user_correction(self, corrected_emotion: str) -> EmotionAssessment:
        emo = (corrected_emotion or "calm").strip().lower()
        cat = next((c for c, vals in EMOTION_CATEGORIES.items() if emo in vals), "complex")
        self.current = EmotionAssessment(
            primary_emotion=emo,
            category=cat,
            confidence=1.0,
            uncertain=False,
            mode="listening" if cat == "difficult" else "balanced",
            suggested_tone="respecting user's own stated feeling",
            intensity=0.75,
            user_corrected=True,
        )
        self.history.append(self.current)
        return self.current


_ENGINE = EmotionalIntelligenceEngine()


def get_emotion_engine() -> EmotionalIntelligenceEngine:
    return _ENGINE


def detect_greeting_context(text: str, returning_session: bool = False) -> dict[str, Any]:
    """Resolve AYAT's cultural greeting priority and distinct avatar gesture."""
    t = (text or "").strip().lower()
    if any(k in t for k in ("assalam", "salam", "as-salamu", "asalamu")):
        return {
            "priority": 2,
            "kind": "reply_wa_alaikum_assalam",
            "reply": "Wa Alaikum Assalam Wa Rahmatullahi Wa Barakatuh, Tarik! Kaise ho?",
            "gesture": "salaam_hand_heart",
            "voice_style": "affectionate",
        }
    if any(k in t for k in ("namaste", "namaskar", "pranam")):
        return {
            "priority": 3,
            "kind": "namaste_social",
            "reply": "Namaste! Aap kaise hain? Khushi hui aapse milkar.",
            "gesture": "namaste_anjali",
            "voice_style": "calm",
        }
    if returning_session:
        return {
            "priority": 4,
            "kind": "returning_conversation",
            "reply": "Assalamu Alaikum, Tarik! Phir se milkar achha laga — aage kahan se shuru karein?",
            "gesture": "salaam_hand_heart",
            "voice_style": "affectionate",
        }
    return {
        "priority": 1,
        "kind": "primary_salaam",
        "reply": "Assalamu Alaikum, Tarik! Kaise ho? Alhamdulillah, tumse baat karke achha lagta hai.",
        "gesture": "salaam_hand_heart",
        "voice_style": "affectionate",
    }

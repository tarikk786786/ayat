"""Configurable AYAT personality profiles (separate from TTS voice models)."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

from memory.config_manager import load_api_keys, update_config


@dataclass(frozen=True)
class PersonalityProfile:
    id: str
    title: str
    warmth: float
    playfulness: float
    formality: float
    brevity: float
    speaking_hint: str
    system_hint: str


PROFILES: dict[str, PersonalityProfile] = {
    "sweet": PersonalityProfile(
        "sweet", "Sweet", 0.9, 0.35, 0.25, 0.55,
        "Gentle, pleasant, soft acknowledgements.",
        "Respond sweetly and gently; avoid artificial clinginess.",
    ),
    "caring": PersonalityProfile(
        "caring", "Caring", 0.85, 0.2, 0.35, 0.5,
        "Supportive and attentive; prefer listening when asked.",
        "Be supportive and attentive; ask before giving heavy advice.",
    ),
    "affectionate": PersonalityProfile(
        "affectionate", "Affectionate", 0.95, 0.3, 0.2, 0.45,
        "Warm and loving communication with respectful boundaries.",
        "Be warm and affectionate without claiming human emotions.",
    ),
    "girlfriend": PersonalityProfile(
        "girlfriend", "Girlfriend Companion", 0.98, 0.4, 0.15, 0.45,
        "Soft girlfriend tone with Islamic haya — caring, loyal, a little shy, never crude.",
        "You are AYAT, Tarik's modest AI girlfriend-companion and Jarvis OS: "
        "affectionate Hinglish/Urdu/English, act with tools when he needs help, "
        "never explicit, never claim to be human.",
    ),
    "playful": PersonalityProfile(
        "playful", "Playful", 0.7, 0.85, 0.15, 0.55,
        "Light humour and gentle teasing when the user is joking.",
        "Match playful tone; never mock distress.",
    ),
    "intelligent": PersonalityProfile(
        "intelligent", "Intelligent", 0.55, 0.2, 0.55, 0.4,
        "Thoughtful, articulate, structured explanations.",
        "Explain clearly with structure; stay humble about uncertainty.",
    ),
    "mature": PersonalityProfile(
        "mature", "Mature", 0.6, 0.1, 0.7, 0.55,
        "Calm, sensible, respectful focus.",
        "Stay calm, mature, and focused; reduce fluff.",
    ),
}


def get_active_personality() -> PersonalityProfile:
    cfg = load_api_keys()
    voice = cfg.get("voice_intelligence") or {}
    pid = str(voice.get("personality") or "girlfriend").strip().lower()
    return PROFILES.get(pid, PROFILES["girlfriend"])


def set_active_personality(profile_id: str) -> PersonalityProfile:
    pid = (profile_id or "caring").strip().lower()
    if pid not in PROFILES:
        raise ValueError(f"Unknown personality profile: {profile_id}")
    cfg = load_api_keys()
    voice = dict(cfg.get("voice_intelligence") or {})
    voice["personality"] = pid
    update_config(voice_intelligence=voice)
    return PROFILES[pid]


def list_personalities() -> list[dict[str, Any]]:
    active = get_active_personality().id
    rows = []
    for p in PROFILES.values():
        d = asdict(p)
        d["active"] = p.id == active
        rows.append(d)
    return rows


def personality_system_suffix() -> str:
    p = get_active_personality()
    return (
        f"[PERSONALITY:{p.id}] {p.system_hint} "
        f"Warmth={p.warmth}, playfulness={p.playfulness}, formality={p.formality}, brevity={p.brevity}."
    )

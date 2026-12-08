"""AYAT Human Voice & Emotional Intelligence System (Phase 1 façade)."""
from __future__ import annotations

from core.human_voice.adapters import adapter_summary, list_adapters
from core.human_voice.emotion_layers import analyze_emotion_layers
from core.human_voice.language_intel import analyze_language
from core.human_voice.pipeline import list_capability_map, prepare_speak, process_text_turn, system_status
from core.human_voice.personality import get_active_personality, list_personalities, set_active_personality
from core.human_voice.specialists import list_specialists, specialist_summary

__all__ = [
    "adapter_summary",
    "analyze_emotion_layers",
    "analyze_language",
    "get_active_personality",
    "list_adapters",
    "list_capability_map",
    "list_personalities",
    "list_specialists",
    "prepare_speak",
    "process_text_turn",
    "set_active_personality",
    "specialist_summary",
    "system_status",
]

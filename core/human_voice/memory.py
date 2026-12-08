"""Voice-specific preference memory (consent-aware; no silent enrollment)."""
from __future__ import annotations

from typing import Any

from memory.memory_manager import load_memory, remember


# memory_manager only allows fixed categories — store voice prefs under preferences/.
VOICE_KEY_PREFIX = "voice_"


def get_voice_preferences() -> dict[str, Any]:
    mem = load_memory()
    block = mem.get("preferences") or {}
    out: dict[str, Any] = {}
    for key, entry in block.items():
        if not str(key).startswith(VOICE_KEY_PREFIX):
            continue
        short = str(key)[len(VOICE_KEY_PREFIX):]
        if isinstance(entry, dict) and "value" in entry:
            out[short] = entry["value"]
        else:
            out[short] = entry
    return out


def set_voice_preference(key: str, value: Any, *, note: str = "") -> dict[str, Any]:
    k = (key or "").strip()
    if not k:
        raise ValueError("preference key required")
    remember(f"{VOICE_KEY_PREFIX}{k}", str(value), category="preferences")
    return get_voice_preferences()


def default_voice_memory_template() -> dict[str, Any]:
    return {
        "preferred_voice": "",
        "preferred_language": "Hinglish",
        "speaking_style": "warm",
        "speed": 1.0,
        "personality": "caring",
        "backchannel": True,
        "speaker_enrollment": {
            "enabled": False,
            "consent": False,
            "note": "Speaker enrollment is opt-in and consent-based only.",
        },
        "pronunciation_corrections": {},
    }

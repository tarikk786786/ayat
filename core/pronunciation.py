"""core/pronunciation.py — Permanent User Name Pronunciation Dictionary for AYAT.

Ensures 'Tarik Islam' / 'Tariq Islam' is pronounced as TAA-rik Islam (طارق اسلام / तारिक़ इस्लाम),
never 'Tareek', 'Tuh-rick', or 'Te-rik'.
Preserves display_text untouched in chat, memory, and UI; applies overrides strictly to TTS.
Created by Tarik Islam.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from gui.theme import BASE_DIR

PRONUNCIATION_FILE = BASE_DIR / "config" / "pronunciation.json"

DEFAULT_ENTRIES: dict[str, dict[str, str]] = {
    "Tarik Islam": {
        "ipa": "ˈt̪ɑː.rɪk ɪsˈlɑːm",
        "hi-IN": "तारिक़ इस्लाम",
        "ur-IN": "طارق اسلام",
        "en-IN": "Tah-rik Islam",
    },
    "Tariq Islam": {
        "ipa": "ˈt̪ɑː.rɪk ɪsˈlɑːm",
        "hi-IN": "तारिक़ इस्लाम",
        "ur-IN": "طارق اسلام",
        "en-IN": "Tah-rik Islam",
    },
    "Tarik": {
        "ipa": "ˈt̪ɑː.rɪk",
        "hi-IN": "तारिक़",
        "ur-IN": "طارق",
        "en-IN": "Tah-rik",
    },
    "Tariq": {
        "ipa": "ˈt̪ɑː.rɪk",
        "hi-IN": "तारिक़",
        "ur-IN": "طارق",
        "en-IN": "Tah-rik",
    },
}


def load_dictionary() -> dict[str, dict[str, str]]:
    data = {k: dict(v) for k, v in DEFAULT_ENTRIES.items()}
    if PRONUNCIATION_FILE.exists():
        try:
            saved = json.loads(PRONUNCIATION_FILE.read_text(encoding="utf-8"))
            if isinstance(saved, dict):
                for k, v in saved.items():
                    if isinstance(v, dict):
                        data.setdefault(k, {}).update(v)
        except Exception:
            pass
    return data


def save_override(name: str, locale: str, alias: str) -> dict[str, Any]:
    PRONUNCIATION_FILE.parent.mkdir(parents=True, exist_ok=True)
    data = load_dictionary()
    data.setdefault(name, {})[locale] = alias.strip()
    PRONUNCIATION_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"ok": True, "name": name, "locale": locale, "alias": alias.strip()}


def apply_pronunciation(
    display_text: str,
    *,
    engine: str = "vexyl",
    locale: str = "hi-IN",
) -> dict[str, str]:
    """Return structured pronunciation payload without mutating display_text."""
    text = display_text or ""
    d = load_dictionary()
    # Sort longest keys first so 'Tarik Islam' matches before 'Tarik'
    keys = sorted(d.keys(), key=len, reverse=True)
    speech = text
    used_override = ""
    for key in keys:
        pat = re.compile(rf"\b{re.escape(key)}\b", flags=re.IGNORECASE)
        if not pat.search(speech):
            continue
        entry = d[key]
        if engine == "azure_ssml":
            ipa = entry.get("ipa", "ˈt̪ɑː.rɪk")
            rep = f"__PHONEME_{key.replace(' ', '_')}__"
            used_override = f"IPA:{ipa}"
        else:
            rep = entry.get(locale) or entry.get("hi-IN") or entry.get("en-IN") or key
            used_override = rep
        speech = pat.sub(rep, speech)

    return {
        "display_text": display_text,
        "pronunciation_text": speech,
        "pronunciation_engine": engine,
        "pronunciation_locale": locale,
        "pronunciation_override": used_override,
    }

"""tools/test_pronunciation.py — Permanent Tarik / Tariq Islam Pronunciation Test Suite."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core.pronunciation import PRONUNCIATION_FILE, apply_pronunciation, load_dictionary, save_override
from core.text_normalizer import normalize_for_vexyl
from core.voice_router import prepare_speech_payload
from providers.tts_azure import build_ssml

PHRASES = [
    "Hello Tarik.",
    "Good morning, Tarik.",
    "Tarik, how are you?",
    "I missed you, Tarik.",
    "Tarik Islam.",
    "Tarik, I am listening.",
    "Good night, Tarik.",
    "Assalamu Alaikum Tariq Islam.",
]


def test_phrases_across_locales_and_engines():
    for phrase in PHRASES:
        hi = apply_pronunciation(phrase, engine="vexyl", locale="hi-IN")
        ur = apply_pronunciation(phrase, engine="vexyl", locale="ur-IN")
        en = apply_pronunciation(phrase, engine="sarvam", locale="en-IN")
        assert hi["display_text"] == phrase
        assert "तारिक़" in hi["pronunciation_text"]
        assert "طارق" in ur["pronunciation_text"]
        assert "Tah-rik" in en["pronunciation_text"]
        assert "Tareek" not in en["pronunciation_text"]

        ssml = build_ssml(phrase, voice="ur-IN-GulNeural")
        assert "<phoneme alphabet='ipa' ph='ˈt̪ɑː.rɪk" in ssml

        vex_hi = normalize_for_vexyl(phrase, "hi-IN")
        vex_ur = normalize_for_vexyl(phrase, "ur-IN")
        assert "तारिक़" in vex_hi and "طارق" in vex_ur

        prep = prepare_speech_payload(phrase)
        assert prep["display_text"] == phrase and prep["pronunciation_text"] != phrase


def test_persistent_override_and_restore():
    existed = PRONUNCIATION_FILE.exists()
    orig = PRONUNCIATION_FILE.read_text(encoding="utf-8") if existed else None
    try:
        save_override("Tarik", "en-IN", "TAA-rik")
        d = load_dictionary()
        assert d["Tarik"]["en-IN"] == "TAA-rik"
    finally:
        if orig is not None:
            PRONUNCIATION_FILE.write_text(orig, encoding="utf-8")
        elif PRONUNCIATION_FILE.exists():
            PRONUNCIATION_FILE.unlink()


if __name__ == "__main__":
    test_phrases_across_locales_and_engines()
    print("PASS  test_phrases_across_locales_and_engines (8 phrases x 4 engines)")
    test_persistent_override_and_restore()
    print("PASS  test_persistent_override_and_restore")
    print("\nALL PRONUNCIATION TESTS PASSED")

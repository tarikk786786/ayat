"""tools/test_voice_pipeline.py — 15-Utterance Multilingual Voice Pipeline Test."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core.voice_router import (
    detect_language,
    emotion_prosody,
    route_voice,
    split_phrase_boundaries,
    synthesize_speech,
)
from providers.tts_azure import build_ssml

UTTERANCES = [
    ("Everyday Hinglish", "Haan Tarik, aaj kaam kaisa chal raha hai?", "normal", "Hinglish"),
    ("Hindi conversation", "नमस्ते तारिक, आज आप कैसे हैं?", "caring", "Hindi"),
    ("Urdu script", "السلام علیکم طارق، آج آپ کیسے ہیں؟", "affectionate", "Indian Urdu"),
    ("Roman Urdu", "Assalam Alaikum Tarik, shukriya aapka din kaisa raha?", "affectionate", "Indian Urdu"),
    ("English-Hindi mixed", "Tarik, aaj hum AYAT ka UI aur voice pipeline test kar rahe hain.", "curious", "Hinglish"),
    ("Affectionate", "Mera dil chahta hai tum thoda aaram bhi kar lo, Tarik.", "affectionate", "Hinglish"),
    ("Playful", "Accha ji, itni jaldi haar maan li? Chalo phir se try karte hain.", "playful", "Hinglish"),
    ("Reassuring", "Fikar mat karo, sab theek ho jayega, main yahin hoon.", "caring", "Hinglish"),
    ("Sad", "Mujhe afsos hai ki aaj tumhara din mushkil tha.", "sad", "Hinglish"),
    ("Curious", "Wait, yeh naya model kaise kaam karta hai? Mujhe bhi batao.", "curious", "Hinglish"),
    ("Serious", "Please verify the security permissions before running that command.", "serious", "Indian English"),
    ("Longer paragraph", "Tarik, humne aaj AYAT ka poora architecture upgrade kiya hai. Ismein 8-brain routing hai, Islamic knowledge verified sources ke saath hai, aur Hinglish-Urdu voice pipeline bhi modular hai. Jab bhi tum chaaho hum isey aur behtar bana sakte hain.", "normal", "Hinglish"),
    ("Numbers & tech", "Version 3.1 mein 128K context aur 24000 Hz audio streaming hai, Tarik.", "serious", "Hinglish"),
    ("Urdu dua", "InshaAllah sab kuch behtar hoga, Allah hafiz.", "caring", "Indian Urdu"),
    ("English greeting", "Good afternoon Tarik, all 15 subsystems are ready.", "happy", "Indian English"),
    ("Islamic greeting", "Assalamu Alaikum Tarik, kaise ho aap aaj?", "affectionate", "Indian Urdu"),
    ("Eid / Ramadan context", "Ramadan mubarak Tarik, InshaAllah yeh mahina barkat wala ho.", "happy", "Indian Urdu"),
    ("Shukriya / Gratitude", "Alhamdulillah, aapki mehnat dekh kar bohot khushi hui.", "happy", "Hinglish"),
    ("Soft reassurance", "Wa Alaikum Assalam, aap fikar mat kijiye, main saath hoon.", "caring", "Indian Urdu"),
    ("Longer natural dialogue", "Tarik, aaj ka din kaafi busy tha na? Thodi der paani pee lijiye aur aaram kijiye. Jab aap ready hon, hum baaki kaam saath mein complete kar lenge.", "caring", "Hinglish"),
]


def run_tests():
    assert len(UTTERANCES) == 20
    for label, text, emotion, expected_lang in UTTERANCES:
        lang = detect_language(text)
        assert lang == expected_lang, f"{label}: expected {expected_lang}, got {lang}"
        route = route_voice(text)
        pros = emotion_prosody(emotion)
        chunks = split_phrase_boundaries(text, max_chars=140)
        assert len(chunks) >= 1
        assert 0.7 <= pros["pace"] <= 1.3
        res = synthesize_speech(text, emotion=emotion)
        assert "route" in res
        if lang in ("Hinglish", "Indian Urdu"):
            assert route["supported_spoken_language"] is True, f"{label}: supported mode rejected"
        else:
            assert route["supported_spoken_language"] is False, f"{label}: unsupported mode routed"
            assert route["status"] == "UNSUPPORTED_SPOKEN_LANGUAGE"
            assert res["status"] == "UNSUPPORTED_SPOKEN_LANGUAGE"
        print(f"PASS  [{label}] -> {lang} | {route['status']} | chunks={len(chunks)}")

    # A preferred voice cannot override the supported language boundary.
    assert route_voice("Good morning, please check this", preferred_id="vexyl_divya")["supported_spoken_language"] is False
    assert route_voice("السلام علیکم", preferred_id="vexyl_divya")["voice_id"] != "Divya"

    # Unsupported Windows voice locales must not fall back to an arbitrary female voice.
    from core.voice_pipeline import _sapi_synthesize_wav
    assert _sapi_synthesize_wav("Hello", culture="xx-XX") is None

    ssml = build_ssml("السلام علیکم طارق", voice="ur-IN-GulNeural")
    assert "ur-IN-GulNeural" in ssml and "xml:lang='ur-IN'" in ssml
    print("\nALL 20/20 VOICE PIPELINE UTTERANCES PASSED")


if __name__ == "__main__":
    run_tests()

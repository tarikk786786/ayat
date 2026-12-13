"""Fast, dependency-free tests for AYAT's spoken-language routing contract."""
from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core.voice_router import detect_language, route_voice


class VoiceLanguageContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.env = patch.dict(
            os.environ,
            {
                "SARVAM_API_KEY": "",
                "AZURE_SPEECH_KEY": "",
                "AZURE_SPEECH_REGION": "",
                "VEXYL_TTS_URL": "",
            },
        )
        self.env.start()
        self.addCleanup(self.env.stop)

    def test_supported_hinglish_and_urdu_are_recognized(self) -> None:
        samples = (
            ("Haan yaar, aaj kaam kaisa hai?", "Hinglish"),
            ("Assalam Alaikum, shukriya aapka", "Indian Urdu"),
            ("السلام علیکم، آپ کیسے ہیں؟", "Indian Urdu"),
        )
        for utterance, expected in samples:
            with self.subTest(utterance=utterance):
                self.assertEqual(detect_language(utterance), expected)
                route = route_voice(utterance)
                self.assertTrue(route["supported_spoken_language"])
                self.assertNotEqual(route["status"], "UNSUPPORTED_SPOKEN_LANGUAGE")

    def test_hindi_only_and_english_only_are_not_routed(self) -> None:
        samples = (
            "नमस्ते, आज आप कैसे हैं?",
            "Good morning, please check the latest update.",
        )
        for utterance in samples:
            with self.subTest(utterance=utterance):
                route = route_voice(utterance)
                self.assertFalse(route["supported_spoken_language"])
                self.assertEqual(route["status"], "UNSUPPORTED_SPOKEN_LANGUAGE")
                self.assertEqual(route["engine"], "unsupported")
                self.assertEqual(route["voice_id"], "")

    def test_preferred_voice_cannot_override_language_scope(self) -> None:
        english = route_voice(
            "Good morning, please check this.",
            preferred_id="vexyl_divya",
        )
        hindi = route_voice(
            "नमस्ते, आज आप कैसे हैं?",
            preferred_id="vexyl_divya",
        )
        urdu = route_voice(
            "السلام علیکم، آپ کیسے ہیں؟",
            preferred_id="vexyl_divya",
        )
        hinglish = route_voice(
            "Haan yaar, aaj kaam kaisa hai?",
            preferred_id="vexyl_zainab",
        )

        self.assertFalse(english["supported_spoken_language"])
        self.assertFalse(hindi["supported_spoken_language"])
        self.assertNotEqual(urdu["voice_id"], "Divya")
        self.assertNotEqual(hinglish["voice_id"], "Zainab")


if __name__ == "__main__":
    unittest.main(verbosity=2)

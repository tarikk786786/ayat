"""Regression tests for AYAT's dashboard multilingual speech transcription."""
from __future__ import annotations

import base64
import sys
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from providers.stt_whisper import DEFAULT_BEAM_SIZE, DEFAULT_MODEL, WhisperSTT
import core.voice_pipeline as voice_pipeline


class _Segment:
    def __init__(self, text: str):
        self.text = text


class _Info:
    language = "hi"
    language_probability = 0.94


def test_desktop_whisper_accuracy_defaults():
    provider = WhisperSTT({})
    assert DEFAULT_MODEL == "small"
    assert DEFAULT_BEAM_SIZE == 5
    assert provider.model_name == "small"
    assert provider.beam_size == 5
    assert provider.language == ""  # Auto-detect each utterance; don't pin English.


def test_dashboard_transcription_caches_model_and_reads_webm():
    calls = {"loads": 0, "transcribes": 0, "suffix": "", "kwargs": {}}

    class FakeWhisperModel:
        def __init__(self, name, **kwargs):
            calls["loads"] += 1
            assert name == "small"
            assert kwargs["device"] == "cpu"

        def transcribe(self, path, **kwargs):
            calls["transcribes"] += 1
            calls["suffix"] = Path(path).suffix
            calls["kwargs"] = kwargs
            assert Path(path).exists()
            return iter([_Segment("Namaste Tarik, main sun rahi hoon.")]), _Info()

    fake_module = types.ModuleType("faster_whisper")
    fake_module.WhisperModel = FakeWhisperModel
    previous_model = voice_pipeline._WHISPER_MODEL
    previous_module = sys.modules.get("faster_whisper")
    voice_pipeline._WHISPER_MODEL = None
    try:
        sys.modules["faster_whisper"] = fake_module
        audio = base64.b64encode(b"test-webm-payload").decode("ascii")
        data_url = f"data:audio/webm;codecs=opus;base64,{audio}"

        first = voice_pipeline.transcribe_audio(data_url, "auto")
        second = voice_pipeline.transcribe_audio(data_url, "auto")

        assert first["ok"] and second["ok"]
        assert first["text"] == "Namaste Tarik, main sun rahi hoon."
        assert first["language"] == "hi"
        assert first["language_probability"] == 0.94
        assert calls["loads"] == 1
        assert calls["transcribes"] == 2
        assert calls["suffix"] == ".webm"
        assert calls["kwargs"]["language"] is None
        assert calls["kwargs"]["beam_size"] == 5
        assert calls["kwargs"]["temperature"] == 0.0
        assert calls["kwargs"]["vad_filter"] is True
    finally:
        voice_pipeline._WHISPER_MODEL = previous_model
        if previous_module is None:
            sys.modules.pop("faster_whisper", None)
        else:
            sys.modules["faster_whisper"] = previous_module


if __name__ == "__main__":
    test_desktop_whisper_accuracy_defaults()
    test_dashboard_transcription_caches_model_and_reads_webm()
    print("PASS: desktop Whisper accuracy defaults")
    print("PASS: dashboard multilingual transcription cache and WebM handling")

"""Optional WhisperLiveKit adapter — live streaming transcription.

Does not replace the web MediaRecorder → /api/voice/transcribe utterance path
or desktop Gemini Live. Use as a streaming specialist behind this interface.
"""
from __future__ import annotations

from typing import Any


def status() -> dict[str, Any]:
    import importlib.util
    installed = (
        importlib.util.find_spec("whisperlivekit") is not None
        or importlib.util.find_spec("whisper_live") is not None
        or importlib.util.find_spec("whisper_live_kit") is not None
    )
    return {
        "installed": installed,
        "ready": False,
        "status": "deferred" if not installed else "optional",
        "note": (
            "WhisperLiveKit package detected — wire as streaming transport only; "
            "do not open a second mic owner beside Live/MediaRecorder."
            if installed
            else "Not installed. Evaluate https://github.com/QuentinFuxa/WhisperLiveKit before adopting."
        ),
        "github": "https://github.com/QuentinFuxa/WhisperLiveKit",
        "role": "Live transcription using Whisper-based models",
        "primary_asr_today": "faster-whisper via core/voice_pipeline.py",
    }


def start_stream(**_kwargs: Any) -> dict[str, Any]:
    st = status()
    return {
        "ok": False,
        "status": "NOT_STARTED",
        "error": (
            "WhisperLiveKit adapter is registered but not started as a co-primary. "
            "Use utterance Whisper today; enable streaming only after transport review."
        ),
        "specialist": st,
    }

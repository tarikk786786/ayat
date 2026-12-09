"""Ayat Voice Benchmark scaffolding — metrics definitions only until fixtures exist."""
from __future__ import annotations

from typing import Any

BENCHMARKS: tuple[dict[str, str], ...] = (
    {"id": "asr", "measures": "Word error rate and transcription accuracy"},
    {"id": "language_detection", "measures": "Correct language and code-switch recognition"},
    {"id": "emotion", "measures": "Per-class precision/recall plus uncertainty honesty"},
    {"id": "speaker", "measures": "Diarization error and verification (consent fixtures only)"},
    {"id": "tts", "measures": "Naturalness, pronunciation, intelligibility"},
    {"id": "voice_identity", "measures": "Voice consistency and pronunciation across Hinglish and Urdu"},
    {"id": "conversation", "measures": "Meaning, context, intent accuracy"},
    {"id": "latency", "measures": "Time to first transcript and first spoken audio"},
    {"id": "interruption", "measures": "Stop and resume reliability"},
    {"id": "noise", "measures": "Recognition quality under noise profiles"},
    {"id": "memory", "measures": "Correct retrieval and resistance to false memories"},
    {"id": "reliability", "measures": "Reconnection, fallback, recovery success"},
)


def benchmark_plan() -> dict[str, Any]:
    return {
        "ok": True,
        "status": "SCAFFOLD",
        "benchmarks": list(BENCHMARKS),
        "fixtures": "Not bundled — use consented recordings and licensed datasets only.",
        "note": "No fabricated scores. Run tools/test_human_voice_intelligence.py for unit gates.",
    }

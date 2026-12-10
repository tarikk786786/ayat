"""Provider adapter registry for AYAT Human Voice Intelligence.

Registers optional components with honest status. Nothing here installs or
starts a second primary voice OS. Adapters stay replaceable behind this map.
"""
from __future__ import annotations

import importlib.util
from dataclasses import asdict, dataclass
from typing import Any


@dataclass(frozen=True)
class AdapterStatus:
    id: str
    role: str
    status: str  # active | available | optional | deferred | excluded
    package: str
    notes: str
    installed: bool = False

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _has(pkg: str) -> bool:
    if not pkg:
        return False
    try:
        return importlib.util.find_spec(pkg) is not None
    except Exception:
        return False


# Catalog only — do not treat deferred entries as runtime features.
_ADAPTERS: tuple[tuple[str, str, str, str, str], ...] = (
    ("faster_whisper", "asr", "active", "faster_whisper", "Primary local ASR via voice_pipeline / stt_whisper"),
    ("vexyl_tts", "tts", "active", "", "Primary Indian TTS when VEXYL_TTS_URL is healthy"),
    ("sarvam_tts", "tts", "optional", "", "Cloud Hinglish TTS when SARVAM_API_KEY is set"),
    ("azure_tts", "tts", "optional", "", "Neural TTS when AZURE_SPEECH_KEY+REGION set"),
    ("piper_tts", "tts", "optional", "", "providers/tts_piper.py offline ladder"),
    ("indicf5", "tts", "deferred", "", "Catalogued in voice_router; verify Odia/Hindi quality before sole use"),
    ("openwakeword", "wake", "optional", "openwakeword", "Desktop wake via core/wake_word.py"),
    ("silero_vad", "vad", "optional", "silero_vad", "Package may be installed; not yet the driven VAD primary"),
    ("deepfilternet", "denoise", "deferred", "df", "Reserved; AUDIO_PROFILES flags are metadata today"),
    ("pyannote", "diarization", "deferred", "pyannote.audio", "Speaker segmentation — not identity"),
    ("speechbrain", "speaker", "deferred", "speechbrain", "Research speaker/enhancement stack"),
    ("wespeaker", "speaker", "deferred", "", "Speaker embeddings candidate"),
    ("emotion2vec", "vocal_emotion", "deferred", "", "Vocal emotion research; not Indian-language certified"),
    ("sensevoice", "vocal_emotion", "deferred", "", "CJK+EN SenseVoiceSmall only — NOT Hindi/Urdu/Odia emotion"),
    ("openaudio", "sound_events", "deferred", "", "Sound events / enhancement candidate"),
    ("bolo_speech", "speech_platform", "deferred", "", "Evaluate as optional all-in-one backend; validate Odia/Urdu/female voices"),
    ("pipecat", "orchestrator", "deferred", "pipecat", "Future orchestrator adapter — not co-primary with Live"),
    ("livekit", "transport", "deferred", "livekit", "Future WebRTC transport — must not own a second mic path"),
    ("whisperlivekit", "streaming_asr", "deferred", "", "Future streaming ASR adapter"),
    ("bodhan_indic_speak", "tts", "excluded", "", "Indic Open Model License prohibits companion/emotional-dependency apps"),
)


def list_adapters() -> list[dict[str, Any]]:
    out: list[AdapterStatus] = []
    for aid, role, status, pkg, notes in _ADAPTERS:
        installed = _has(pkg) if pkg else False
        # Active ASR is installed when faster_whisper is present.
        if aid == "faster_whisper" and installed:
            status = "active"
        elif aid == "faster_whisper" and not installed:
            status = "optional"
        out.append(
            AdapterStatus(
                id=aid,
                role=role,
                status=status,
                package=pkg or "(external service)",
                notes=notes,
                installed=installed,
            )
        )
    return [a.to_dict() for a in out]


def adapter_summary() -> dict[str, Any]:
    rows = list_adapters()
    by_status: dict[str, int] = {}
    for r in rows:
        by_status[r["status"]] = by_status.get(r["status"], 0) + 1
    specialists = {}
    try:
        from core.human_voice.specialists import specialist_summary
        specialists = specialist_summary()
    except Exception as exc:
        specialists = {"ok": False, "error": str(exc), "specialists": []}
    return {
        "adapters": rows,
        "counts": by_status,
        "specialists": specialists,
        "primary_transports": ["desktop_gemini_live_or_pipeline", "web_mediarecorder_utterance"],
        "forbidden": [
            "Do not run Pipecat + LiveKit Agents + TEN as three competing primaries",
            "Do not claim SenseVoiceSmall for Hindi/Urdu/Odia emotion",
            "Do not treat diarization as identity recognition",
            "Do not open WhisperLiveKit as a second microphone owner",
        ],
    }

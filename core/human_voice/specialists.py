"""Specialist audio components for AYAT Human Voice Intelligence.

These are not Google/OpenAI chat models. Each entry is a focused tool with a
replaceable adapter. Heavy packages are probed, never force-installed.
"""
from __future__ import annotations

import importlib.util
from typing import Any


def _has(pkg: str) -> bool:
    if not pkg:
        return False
    try:
        return importlib.util.find_spec(pkg) is not None
    except Exception:
        return False


SPECIALISTS: tuple[dict[str, Any], ...] = (
    {
        "id": "silero_vad",
        "name": "Silero VAD",
        "role": "Detects when somebody starts and stops speaking",
        "github": "https://github.com/snakers4/silero-vad",
        "packages": ("silero_vad", "torch"),
        "module": "core.human_voice.vad_silero",
        "license": "MIT",
        "default_status": "optional",
    },
    {
        "id": "deepfilternet",
        "name": "DeepFilterNet",
        "role": "Reduces background noise",
        "github": "https://github.com/Rikorose/DeepFilterNet",
        "packages": ("df", "deepfilternet"),
        "module": "core.human_voice.denoise",
        "license": "MIT / Apache-2.0 (verify per release)",
        "default_status": "optional",
    },
    {
        "id": "openwakeword",
        "name": "openWakeWord",
        "role": "Recognises a custom wake phrase such as Ayat",
        "github": "https://github.com/dscripka/openWakeWord",
        "packages": ("openwakeword",),
        "module": "core.wake_word",
        "license": "Apache-2.0",
        "default_status": "optional",
    },
    {
        "id": "pyannote_audio",
        "name": "pyannote.audio",
        "role": "Distinguishes different speakers and their speaking turns",
        "github": "https://github.com/pyannote/pyannote-audio",
        "packages": ("pyannote.audio",),
        "module": "core.human_voice.diarization",
        "license": "MIT (models often gated on Hugging Face)",
        "default_status": "deferred",
    },
    {
        "id": "whisperlivekit",
        "name": "WhisperLiveKit",
        "role": "Live transcription using Whisper-based models",
        "github": "https://github.com/QuentinFuxa/WhisperLiveKit",
        "packages": ("whisperlivekit", "whisper_live"),
        "module": "core.human_voice.streaming_asr",
        "license": "Verify upstream LICENSE",
        "default_status": "deferred",
    },
)


def _probe_specialist(spec: dict[str, Any]) -> dict[str, Any]:
    installed_pkgs = [p for p in spec["packages"] if _has(p)]
    installed = bool(installed_pkgs)
    status = spec["default_status"]
    detail = ""
    runtime: dict[str, Any] = {}

    # Live probes for modules that expose status()
    try:
        mod = __import__(spec["module"], fromlist=["status"])
        if hasattr(mod, "status"):
            runtime = dict(mod.status() or {})
            if runtime.get("ready"):
                status = "available"
            elif runtime.get("installed") or installed:
                status = runtime.get("status") or ("optional" if status == "deferred" else status)
            detail = str(runtime.get("note") or runtime.get("detail") or "")
            installed = bool(runtime.get("installed", installed))
    except Exception as exc:
        detail = f"probe error: {type(exc).__name__}: {exc}"

    if spec["id"] == "openwakeword":
        try:
            from core import wake_word
            installed = wake_word.is_installed()
            ready = wake_word.is_ready()
            status = "available" if ready else ("optional" if installed else "optional")
            detail = (
                f"Wake phrase UX: {wake_word.wake_phrase_label()}. "
                f"Model: {wake_word.active_wake_model()}. "
                f"{'Ready' if ready else 'Install/download from Voice Studio or desktop settings'}."
            )
            runtime = {
                "ready": ready,
                "model": wake_word.active_wake_model(),
                "phrase": wake_word.wake_phrase_label(),
            }
        except Exception as exc:
            detail = f"wake_word probe failed: {exc}"

    return {
        "id": spec["id"],
        "name": spec["name"],
        "role": spec["role"],
        "github": spec["github"],
        "license": spec["license"],
        "status": status,
        "installed": installed,
        "installed_packages": installed_pkgs,
        "detail": detail,
        "runtime": runtime,
        "module": spec["module"],
    }


def list_specialists() -> list[dict[str, Any]]:
    return [_probe_specialist(s) for s in SPECIALISTS]


def specialist_summary() -> dict[str, Any]:
    rows = list_specialists()
    return {
        "ok": True,
        "specialists": rows,
        "policy": [
            "Specialists are optional adapters behind core/human_voice — not competing voice OS primaries.",
            "Do not treat pyannote diarization as identity recognition.",
            "Custom 'Ayat' wake models must be trained/consent-verified; hey_jarvis remains fallback until then.",
            "WhisperLiveKit must not open a second mic owner beside Live/MediaRecorder.",
        ],
    }

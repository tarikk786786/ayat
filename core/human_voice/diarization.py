"""Optional pyannote.audio adapter — speaker turns (not identity)."""
from __future__ import annotations

from typing import Any


def status() -> dict[str, Any]:
    import importlib.util
    installed = importlib.util.find_spec("pyannote.audio") is not None
    return {
        "installed": installed,
        "ready": False,
        "status": "deferred" if not installed else "optional",
        "note": (
            "pyannote models usually need a Hugging Face token and user acceptance. "
            "Diarization answers who spoke when — not legal identity. Consent required for enrollment."
            if installed
            else "Not installed. Optional: pip install pyannote.audio (heavy; GPU recommended)."
        ),
        "github": "https://github.com/pyannote/pyannote-audio",
        "role": "Distinguishes different speakers and their speaking turns",
        "identity_claim": False,
    }


def diarize_file(path: str) -> dict[str, Any]:
    """Run diarization when configured; otherwise return honest unavailable."""
    st = status()
    if not st["installed"]:
        return {"ok": False, "status": "UNAVAILABLE", "error": st["note"], "segments": []}
    try:
        import os
        from pyannote.audio import Pipeline
        token = (os.getenv("HUGGINGFACE_TOKEN") or os.getenv("HF_TOKEN") or "").strip()
        if not token:
            return {
                "ok": False,
                "status": "NEEDS_HF_TOKEN",
                "error": "Set HUGGINGFACE_TOKEN to use gated pyannote models",
                "segments": [],
            }
        pipeline = Pipeline.from_pretrained("pyannote/speaker-diarization-3.1", use_auth_token=token)
        diarization = pipeline(path)
        segments = []
        for turn, _, speaker in diarization.itertracks(yield_label=True):
            segments.append({
                "start": round(float(turn.start), 3),
                "end": round(float(turn.end), 3),
                "speaker": str(speaker),
            })
        return {
            "ok": True,
            "status": "OK",
            "segments": segments,
            "note": "Speaker labels are session-local (SPEAKER_00…), not verified identities.",
        }
    except Exception as exc:
        return {"ok": False, "status": "FAILED", "error": f"{type(exc).__name__}: {exc}", "segments": []}

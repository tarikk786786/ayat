"""Optional Silero VAD adapter — speech start/stop detection.

Primary desktop turn-taking remains PipelineEngine energy VAD / Gemini Live.
When Silero (or torch hub) is available, `is_speech` can refine speech frames.
Never required for AYAT to run.
"""
from __future__ import annotations

import threading
from typing import Any

import numpy as np

_LOCK = threading.RLock()
_MODEL = None
_UTILS = None
_LOAD_ERROR = ""


def status() -> dict[str, Any]:
    installed = False
    try:
        import importlib.util
        installed = (
            importlib.util.find_spec("torch") is not None
            or importlib.util.find_spec("silero_vad") is not None
        )
    except Exception:
        installed = False
    ready = False
    note = "Not loaded until first is_speech() call"
    with _LOCK:
        ready = _MODEL is not None
        err = _LOAD_ERROR
    if err:
        note = err
    elif ready:
        note = "Silero VAD model loaded"
    elif installed:
        note = "torch/silero present — model loads lazily on first use"
    else:
        note = "Install torch (and optionally silero-vad) to enable neural VAD"
    return {
        "installed": installed,
        "ready": ready,
        "status": "available" if ready else ("optional" if installed else "optional"),
        "note": note,
        "github": "https://github.com/snakers4/silero-vad",
        "role": "Detects when somebody starts and stops speaking",
    }


def _ensure_model() -> bool:
    global _MODEL, _UTILS, _LOAD_ERROR
    with _LOCK:
        if _MODEL is not None:
            return True
        try:
            import torch
            model, utils = torch.hub.load(
                repo_or_dir="snakers4/silero-vad",
                model="silero_vad",
                trust_repo=True,
                onnx=False,
            )
            _MODEL = model
            _UTILS = utils
            _LOAD_ERROR = ""
            return True
        except Exception as exc:
            _LOAD_ERROR = f"Silero load failed: {type(exc).__name__}: {exc}"
            _MODEL = None
            _UTILS = None
            return False


def is_speech(pcm_float32: np.ndarray, sample_rate: int = 16000) -> dict[str, Any]:
    """Return speech probability for one mono float32 frame.

    Falls back to energy heuristic when Silero is unavailable — never raises.
    """
    arr = np.asarray(pcm_float32, dtype=np.float32).flatten()
    if arr.size == 0:
        return {"ok": False, "speech": False, "prob": 0.0, "backend": "empty"}

    rms = float(np.sqrt(np.mean(arr * arr)))
    energy_speech = rms >= 0.012

    if not _ensure_model():
        return {
            "ok": True,
            "speech": energy_speech,
            "prob": min(1.0, rms * 40.0),
            "backend": "energy_fallback",
            "note": _LOAD_ERROR or "Silero unavailable",
        }

    try:
        import torch
        # Silero expects 16 kHz mono chunks (typically 512 samples @ 16k).
        if sample_rate != 16000 and arr.size > 1:
            # Cheap linear resample for short frames.
            duration = arr.size / float(sample_rate)
            target = max(1, int(duration * 16000))
            x_old = np.linspace(0.0, 1.0, num=arr.size, endpoint=False)
            x_new = np.linspace(0.0, 1.0, num=target, endpoint=False)
            arr = np.interp(x_new, x_old, arr).astype(np.float32)
        tensor = torch.from_numpy(arr)
        with torch.no_grad():
            # get_speech_timestamps needs longer audio; for frames use model directly.
            prob = float(_MODEL(tensor, 16000).item()) if hasattr(_MODEL, "__call__") else float(energy_speech)
        return {
            "ok": True,
            "speech": prob >= 0.5,
            "prob": round(prob, 4),
            "backend": "silero",
        }
    except Exception as exc:
        return {
            "ok": True,
            "speech": energy_speech,
            "prob": min(1.0, rms * 40.0),
            "backend": "energy_fallback",
            "note": f"{type(exc).__name__}: {exc}",
        }

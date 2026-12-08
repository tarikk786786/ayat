"""Optional DeepFilterNet adapter — background noise reduction."""
from __future__ import annotations

from typing import Any

import numpy as np

_MODEL = None
_STATE = None
_LOAD_ERROR = ""


def status() -> dict[str, Any]:
    import importlib.util
    installed = (
        importlib.util.find_spec("df") is not None
        or importlib.util.find_spec("deepfilternet") is not None
    )
    return {
        "installed": installed,
        "ready": _MODEL is not None,
        "status": "available" if _MODEL is not None else "optional",
        "note": _LOAD_ERROR or (
            "DeepFilterNet present" if installed else "pip install deepfilternet (optional)"
        ),
        "github": "https://github.com/Rikorose/DeepFilterNet",
        "role": "Reduces background noise",
    }


def enhance(pcm_float32: np.ndarray, sample_rate: int = 48000) -> dict[str, Any]:
    """Enhance mono float audio when DeepFilterNet is installed; else pass-through."""
    global _MODEL, _STATE, _LOAD_ERROR
    arr = np.asarray(pcm_float32, dtype=np.float32).flatten()
    if arr.size == 0:
        return {"ok": False, "audio": arr, "backend": "empty"}

    try:
        from df.enhance import enhance as df_enhance, init_df
        if _MODEL is None:
            _MODEL, _STATE, _ = init_df()
            _LOAD_ERROR = ""
        import torch
        wav = torch.from_numpy(arr).unsqueeze(0)
        out = df_enhance(_MODEL, _STATE, wav)
        enhanced = out.squeeze(0).detach().cpu().numpy().astype(np.float32)
        return {"ok": True, "audio": enhanced, "backend": "deepfilternet", "sample_rate": sample_rate}
    except Exception as exc:
        _LOAD_ERROR = f"{type(exc).__name__}: {exc}"
        return {
            "ok": True,
            "audio": arr,
            "backend": "passthrough",
            "note": "DeepFilterNet unavailable — returned original audio",
            "error": _LOAD_ERROR,
        }

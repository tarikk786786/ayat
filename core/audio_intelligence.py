"""core/audio_intelligence.py — AYAT Smart Audio Intelligence Engine.

Provides real microphone & speaker discovery via sounddevice/PortAudio,
5 audio optimization profiles, purely in-memory local SNR/clipping calibration
(never saving or uploading raw audio), and automatic device selection with
manual override and disconnect fallback.
Created by Tarik Islam.
"""
from __future__ import annotations

import math
from typing import Any

AUDIO_PROFILES: dict[str, dict[str, Any]] = {
    "Smart Conversation": {"sample_rate": 48000, "channels": 1, "echo_cancellation": True, "noise_suppression": True, "agc": True, "latency": "low"},
    "Noisy Environment": {"sample_rate": 48000, "channels": 1, "echo_cancellation": True, "noise_suppression": True, "agc": True, "latency": "medium"},
    "Headphones": {"sample_rate": 48000, "channels": 1, "echo_cancellation": False, "noise_suppression": True, "agc": False, "latency": "low"},
    "Studio / Natural Voice": {"sample_rate": 48000, "channels": 1, "echo_cancellation": False, "noise_suppression": False, "agc": False, "latency": "medium"},
    "Low-Latency Mode": {"sample_rate": 16000, "channels": 1, "echo_cancellation": True, "noise_suppression": True, "agc": True, "latency": "lowest"},
}


def discover_audio_devices() -> dict[str, Any]:
    """Enumerate real system input and output audio devices via sounddevice."""
    try:
        import sounddevice as sd
        devices = sd.query_devices()
        hostapis = sd.query_hostapis()
        def_in = sd.default.device[0]
        def_out = sd.default.device[1]
    except Exception as e:
        return {"ok": False, "status": "UNAVAILABLE", "error": str(e), "inputs": [], "outputs": []}

    inputs, outputs = [], []
    for idx, d in enumerate(devices):
        api_name = hostapis[d["hostapi"]]["name"] if d["hostapi"] < len(hostapis) else "Unknown"
        entry = {
            "index": idx,
            "name": d["name"],
            "hostapi": api_name,
            "default_samplerate": int(d.get("default_samplerate", 48000)),
            "max_input_channels": int(d.get("max_input_channels", 0)),
            "max_output_channels": int(d.get("max_output_channels", 0)),
        }
        if entry["max_input_channels"] > 0:
            entry["is_default"] = (idx == def_in)
            inputs.append(entry)
        if entry["max_output_channels"] > 0:
            entry["is_default"] = (idx == def_out)
            outputs.append(entry)

    return {
        "ok": True,
        "status": "AVAILABLE",
        "default_input": def_in,
        "default_output": def_out,
        "inputs": inputs,
        "outputs": outputs,
    }


def score_signal(samples) -> dict[str, Any]:
    """Score audio samples in-memory (RMS, clipping ratio, SNR estimate, 0-100 quality)."""
    import numpy as np
    arr = np.asarray(samples, dtype=np.float32).flatten()
    if arr.size == 0:
        return {"ok": False, "score": 0.0, "rms": 0.0, "peak": 0.0, "clipping_ratio": 0.0, "snr_db": 0.0, "status": "NO_SIGNAL"}

    rms = float(np.sqrt(np.mean(arr ** 2)))
    peak = float(np.max(np.abs(arr)))
    clipping_ratio = float(np.mean(np.abs(arr) >= 0.98))
    noise_floor = float(np.percentile(np.abs(arr), 15)) + 1e-6
    snr_db = 20.0 * math.log10(max(rms, 1e-6) / noise_floor)

    score = 50.0
    if rms > 0.003:
        score += min(30.0, max(0.0, snr_db * 1.2))
    else:
        score -= 25.0  # too quiet / muted
    score -= min(40.0, clipping_ratio * 400.0)
    score = round(max(0.0, min(100.0, score)), 1)

    return {
        "ok": True,
        "score": score,
        "rms": round(rms, 5),
        "peak": round(peak, 4),
        "clipping_ratio": round(clipping_ratio, 4),
        "snr_db": round(snr_db, 1),
        "status": "CLIPPING" if clipping_ratio > 0.02 else ("QUIET" if rms < 0.002 else "HEALTHY"),
    }


def calibrate_microphone(device_index: int | None = None, duration_sec: float = 0.5) -> dict[str, Any]:
    """Locally record short buffer in RAM, evaluate clarity/SNR, and discard audio immediately."""
    try:
        import sounddevice as sd
        dev_info = sd.query_devices(device_index, kind="input")
        sr = int(dev_info.get("default_samplerate") or 48000)
        rec = sd.rec(int(duration_sec * sr), samplerate=sr, channels=1, dtype="float32", device=device_index)
        sd.wait()
        res = score_signal(rec)
        res["device"] = dev_info["name"]
        res["sample_rate"] = sr
        return res
    except Exception as e:
        return {"ok": False, "status": "UNAVAILABLE", "error": str(e), "score": 0.0}


def select_best_devices(
    saved_input: str | None = None,
    saved_output: str | None = None,
    manual_override: bool = False,
) -> dict[str, Any]:
    """Select best available input & output devices with safe fallback."""
    disc = discover_audio_devices()
    if not disc["ok"]:
        return {"ok": False, "status": "UNAVAILABLE", "input": None, "output": None, "reason": disc.get("error", "")}

    inputs, outputs = disc["inputs"], disc["outputs"]
    chosen_in = None
    if saved_input:
        chosen_in = next((d for d in inputs if d["name"] == saved_input), None)
    if chosen_in is None:
        chosen_in = next((d for d in inputs if d.get("is_default")), inputs[0] if inputs else None)

    chosen_out = None
    if saved_output:
        chosen_out = next((d for d in outputs if d["name"] == saved_output), None)
    if chosen_out is None:
        chosen_out = next((d for d in outputs if d.get("is_default")), outputs[0] if outputs else None)

    fallback_used = bool((saved_input and (not chosen_in or chosen_in["name"] != saved_input)) or (saved_output and (not chosen_out or chosen_out["name"] != saved_output)))
    return {
        "ok": True,
        "status": "FALLBACK_USED" if fallback_used else "OPTIMAL",
        "manual_override": manual_override,
        "input": chosen_in,
        "output": chosen_out,
        "input_count": len(inputs),
        "output_count": len(outputs),
    }

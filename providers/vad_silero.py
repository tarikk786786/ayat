"""Silero VAD — Local voice activity detection for turn-taking and barge-in.

Silero VAD is MIT-licensed, runs entirely on CPU, and provides frame-level
speech probability without any network dependency. It is the standard choice
for local, offline voice activity detection in Python.

This provider wraps the Silero model to emit a simple probability per audio
frame, which the AYAT engine uses for:
  - Auto turn-end detection (when push-to-talk is off)
  - Barge-in detection while the assistant is speaking
  - Echo-tail gating (to avoid hearing our own voice)

The model runs at 16 kHz (native) or 8 kHz; we resample microphone audio
to 16 kHz before feeding it. The model returns a single float [0, 1] per
chunk, which we treat as speech probability.
"""
from __future__ import annotations

import asyncio
import time
from importlib.util import find_spec
from typing import AsyncIterator, Optional

import numpy as np

from . import audio
from .base import DEFAULT_CAPS, Field


# Silero VAD operates at 16 kHz or 8 kHz. Our microphone is at 16 kHz.
_SILERO_SR = 16000
# The model expects 512-sample chunks at 16 kHz = 32 ms
_SILERO_CHUNK = 512
# How many chunks to buffer before yielding a decision (smoothing)
_VAD_SMOOTH_N = 4


class SileroVAD:
    """Local VAD using Silero (onnxruntime). Returns speech probability per frame."""

    def __init__(self, cfg: dict):
        try:
            self.threshold = float(cfg.get("threshold", 0.5))
        except (ValueError, TypeError):
            self.threshold = 0.5
        try:
            self.min_speech_ms = int(cfg.get("min_speech_ms", 250))
        except (ValueError, TypeError):
            self.min_speech_ms = 250
        try:
            self.min_silence_ms = int(cfg.get("min_silence_ms", 700))
        except (ValueError, TypeError):
            self.min_silence_ms = 700
        try:
            self.max_speech_s = float(cfg.get("max_speech_s", 30.0))
        except (ValueError, TypeError):
            self.max_speech_s = 30.0
        self._model = None
        self._state = None
        self._log = cfg.get("log") or (lambda m: None)
        self.caps = dict(DEFAULT_CAPS)
        self.caps["vad"] = True

    def _load_blocking(self):
        import onnxruntime as ort
        from huggingface_hub import hf_hub_download

        # Silero VAD (onnx-community/silero-vad) - MIT licensed
        repo = "onnx-community/silero-vad"
        filename = "onnx/model.onnx"
        path = hf_hub_download(repo_id=repo, filename=filename)
        session = ort.InferenceSession(path, providers=["CPUExecutionProvider"])
        # Initial hidden state: (2, 1, 128) for Silero VAD
        state = np.zeros((2, 1, 128), dtype=np.float32)
        return session, state

    async def _ensure_model(self):
        if self._model is not None:
            return self._model, self._state
        if find_spec("onnxruntime") is None:
            raise RuntimeError("onnxruntime not installed — install it from the providers panel")
        if find_spec("huggingface_hub") is None:
            raise RuntimeError("huggingface_hub not installed — install it from the providers panel")
        self._model, self._state = await asyncio.to_thread(self._load_blocking)
        self._log("SYS: Silero VAD model loaded")
        return self._model, self._state

    def _process_chunk(self, model, state, chunk: np.ndarray, sample_rate: int = 16000) -> tuple[float, np.ndarray]:
        """Process a 512-sample chunk, return (speech_prob, new_state)."""
        # Input shape: (1, 512), state: (2, 1, 128), sr: scalar
        ort_inputs = {"input": chunk.reshape(1, -1), "state": state, "sr": np.array([sample_rate], dtype=np.int64)}
        ort_outs = model.run(None, ort_inputs)
        # Output shape: (1, 1) for prob, (2, 1, 128) for state
        prob = float(ort_outs[0][0][0])
        new_state = ort_outs[1]
        return prob, new_state

    def process_pcm(self, pcm: bytes, sample_rate: int = 16000) -> float:
        """Synchronously score one 512-sample frame; for the audio callback.

        Loads the model on first call (blocking — callers schedule it off the
        callback thread). Returns 0.0 until loaded/ready so a missing model
        can never false-trigger a barge-in.
        """
        if self._model is None:
            try:
                self._model, self._state = self._load_blocking()
            except Exception:
                return 0.0
        chunk_bytes = _SILERO_CHUNK * 2
        frame = bytes(pcm[:chunk_bytes])
        if len(frame) < chunk_bytes:
            frame = frame + b"\x00" * (chunk_bytes - len(frame))
        samples = audio.to_float32(frame)
        prob, self._state = self._process_chunk(
            self._model, self._state, samples, sample_rate)
        return prob

    def reset_state(self) -> None:
        """Reset recurrent state (on TTS start / after interrupt)."""
        if self._model is not None:
            self._state = np.zeros((2, 1, 128), dtype=np.float32)

    async def stream_vad(self, pcm_stream: AsyncIterator[bytes], sample_rate: int = 16000) -> AsyncIterator[float]:
        """Consume PCM stream, yield speech probability per ~32ms frame."""
        model, state = await self._ensure_model()

        # Buffer for resampling and chunking
        buffer = bytearray()
        chunk_bytes = _SILERO_CHUNK * 2  # 16-bit = 2 bytes/sample

        async for pcm in pcm_stream:
            buffer.extend(pcm)
            while len(buffer) >= chunk_bytes:
                frame = buffer[:chunk_bytes]
                buffer = buffer[chunk_bytes:]
                # Convert to float32 [-1, 1]
                samples = audio.to_float32(bytes(frame))
                # Process through Silero
                prob, state = await asyncio.to_thread(self._process_chunk, model, state, samples)
                yield prob

    def probe(self) -> tuple[bool, str]:
        if find_spec("onnxruntime") is None:
            return False, "onnxruntime not installed"
        if find_spec("huggingface_hub") is None:
            return False, "huggingface_hub not installed"
        return True, "Silero VAD (MIT, CPU, offline)"


def _make(cfg: dict) -> SileroVAD:
    return SileroVAD(cfg)


PROVIDER = {
    "id": "silero_vad",
    "kind": "vad",
    "label": "Silero VAD",
    "hint": "Local voice activity detection (MIT, CPU, offline)",
    "requires": ("onnxruntime", "huggingface_hub"),
    "install": "onnxruntime huggingface_hub",
    "needs": (
        Field("threshold", "Speech threshold", kind="number", default=0.5, required=False,
              hint="0.0-1.0, probability above which audio counts as speech"),
        Field("min_speech_ms", "Min speech duration (ms)", kind="number", default=250, required=False,
              advanced=True, hint="Shorter segments are ignored as noise"),
        Field("min_silence_ms", "Min silence duration (ms)", kind="number", default=700, required=False,
              advanced=True, hint="How long silence must last to end a turn"),
        Field("max_speech_s", "Max speech duration (s)", kind="number", default=30.0, required=False,
              advanced=True, hint="Hard cap on a single utterance"),
    ),
    "caps": {"vad": True},
    "factory": _make,
}


def available() -> bool:
    return find_spec("onnxruntime") is not None and find_spec("huggingface_hub") is not None
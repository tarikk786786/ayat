# AYAT (AYYAT) — Personal AI Companion

**Created by:** Tarik Islam  
**Tagline:** *Your world, understood.*  
**Upstream Base:** Built on the open-source architecture of [FatihMakes/Mark-LVIII](https://github.com/FatihMakes/Mark-LVIII), preserving all upstream copyright, licence files (`LICENSE`), and third-party dependency notices.

## Architecture Overview
- **Desktop Spatial OS (`gui/`)**: PyQt6 interface with Deep Emerald (`#103B36`), Champagne Gold (`#C5A46D`), Warm Ivory (`#F7F2E7`), and Charcoal (`#171A1E`) theme (`gui/theme.py`), 3D Reactor (`gui/reactor.py`), 3D Human Avatar (`core/avatar.py`), and 15 subsystem pages (`gui/pages.py`).
- **8-Brain Cognitive Orchestrator (`core/brain_orchestrator.py`)**: Maps Conversation, Reasoning, Coding, Research, Vision, Memory, Fast, and Review roles to `core/gemini.py` and `providers/` (`Ollama`, `LM Studio`, `llama.cpp`, `vLLM`, OpenAI-compatible APIs).
- **Emotional Intelligence (`core/emotion_engine.py`)**: Context-aware classification across positive, difficult, social, and complex emotions with confidence/uncertainty, listening-vs-solution detection, and user correction.
- **Islamic Knowledge & Values (`core/islamic_knowledge.py`)**: 16 Islamic values (Rahmah, Sabr, Shukr, Tawakkul, Haya, Ihsan, Adab, Husn al-Dhann, Afw, Rifq, Sidq, Amanah, Raja, Khawf, Khushu, Ridha), verified Quran/Hadith/Seerah/Tafsir/Duas/Adhkar with source & authenticity grades, Qibla bearing, Hijri date, and Salah time estimation.
- **Language-Aware Voice Router (`core/voice_router.py`)**: Routes Hinglish/Hindi to Sarvam Bulbul V4 Flash (`simran_enhi_companion` / `ishita_enhi_companion`), Indian Urdu to Azure Neural TTS (`ur-IN-GulNeural`), Hindi alternative (`hi-IN-SwaraNeural`), and offline fallbacks (`IndicF5` for Hindi/Bengali/Odia only — not Urdu — and `Piper` Urdu female / `Gemini Live Aoede`). **Updated:** Official MIT-licensed Piper Urdu voice `ur_PK-aegis_female-medium` now catalogued.
- **True Real-Time Barge-In (`main.py`, `providers/vad_silero.py`, `providers/engine_pipeline.py`, `core/echo.py`)**: Silero VAD (ONNX, CPU-only, MIT licensed) monitors microphone during TTS playback. Combined with EchoGuard (content-based echo cancellation) for dual-gate interruption detection. Conversation state machine: IDLE → LISTENING → THINKING → SPEAKING → INTERRUPTING → LISTENING. Configurable VAD threshold (0.10–0.90) and min speech frames (1–10). Works with Pipeline engine only.
- **Skills, Plugins & Actions (`skills/`, `core/skill_registry.py`, `plugins/`, `actions/`)**: Structured skill manifests + dynamic action/plugin discovery.

## Quick Start & Testing
```powershell
cd C:\Users\tarik\Desktop\BIRIYANI\Mark-LVIII
.\.venv\Scripts\python.exe tools\test_ayat_suite.py
.\.venv\Scripts\python.exe main.py
```

### Environment Variables (Optional Voice Engines)
- `SARVAM_API_KEY` — Enables Sarvam Bulbul V4 Flash (`simran_enhi_companion` / `ishita_enhi_companion`).
- `AZURE_SPEECH_KEY` & `AZURE_SPEECH_REGION` — Enables Azure Neural TTS (`ur-IN-GulNeural` / `hi-IN-SwaraNeural`).
- `config/api_keys.json` (git-ignored) — Stores Gemini API key, assistant name (`AYAT`), user name (`Tarik`), voice (`Aoede`), and UI theme (`#C5A46D`).

---

## True Real-Time Barge-In — Technical Deep Dive

### Components

| File | Role |
|---|---|
| `providers/vad_silero.py` | Silero VAD provider — ONNX runtime, `onnx-community/silero-vad` model, `stream_vad(frame)` returns speech probability (0.0–1.0) |
| `providers/engine_pipeline.py` | PipelineEngine integration — `_vad_frame()`, `_watch_for_turn_end()`, `_reset_vad()`, caps["barge_in"] = True when VAD available |
| `core/echo.py` | EchoGuard — content-based echo cancellation, `is_echo(frame)` returns bool |
| `main.py` | Orchestration — `_process_barge_in_frame()`, `_load_barge_in_vad()`, `_async_interrupt()`, conversation state machine, audio callback integration |
| `gui/providers_panel.py` | Configuration UI — threshold slider, min frames slider, enabled toggle |
| `memory/config_manager.py` | Persistence — `get_barge_in_config()`, `save_barge_in_config()` with `@_locked` decorator |

### Audio Processing Pipeline (Barge-In Path)

```
Microphone (16 kHz, 16-bit mono)
    │
    ▼
┌─────────────────────────────────────┐
│  _listen_audio callback (sounddevice)  │
│  Runs on PortAudio callback thread   │
└─────────────────────────────────────┘
    │
    ├──► During JARVIS speaking (jarvis_speaking=True):
    │       │
    │       ├──► EchoGuard.is_echo(frame)  ──► True = reject (assistant's own voice)
    │       │
    │       └──► SileroVAD.stream_vad(frame) ──► speech_prob
    │               │
    │               ├──► speech_prob >= threshold: speech_frames++
    │               └──► speech_prob < threshold: speech_frames = 0
    │               │
    │               └──► speech_frames >= min_frames: INTERRUPT
    │
    └──► During LISTENING: normal STT processing

INTERRUPT → _async_interrupt() → event loop thread → _handle_interrupt()
    │
    ▼
Conversation State: SPEAKING → INTERRUPTING → LISTENING
    │
    ▼
Frontend HUD: StateChip shows "INTERRUPTED" (RED)
    │
    ▼
TTS cancelled via tts_task.cancel() + _tts_player.stop()
    │
    ▼
STT starts on interruption audio → LLM → TTS (new turn)
```

### Conversation State Machine

```
IDLE
  │  (wake word / PTT press / tool starts)
  ▼
LISTENING ◄──────────────────────────┐
  │  (VAD turn-end / PTT release)    │
  ▼                                  │
THINKING                             │
  │  (LLM streaming / tool calls)    │
  ▼                                  │
SPEAKING ──► (barge-in detected) ──► INTERRUPTING
  ▲                                    │
  │        (TTS cancelled)             │
  │        (STT on interruption)       │
  └────────────────────────────────────┘
```

### Configuration Schema (`config/api_keys.json`)

```json
{
  "barge_in": {
    "enabled": false,
    "threshold": 0.5,
    "min_speech_frames": 3
  }
}
```

### Performance Characteristics

| Metric | Synthetic Benchmark | Notes |
|---|---|---|
| VAD frame latency (mean) | 0.25 ms | 960 samples @ 16 kHz = 60 ms audio per frame |
| VAD frame latency (P99) | 0.48 ms | Well under real-time budget |
| E2E interruption latency (mean) | 103 ms | Mic → VAD → EchoGuard → interrupt → TTS cancel |
| E2E interruption latency (P95) | 128 ms | Target < 200 ms |
| TTS cancellation latency | ~0.001 ms | Async task cancellation |
| CPU (VAD inference) | ~115% (multi-core) | ONNX Runtime uses thread pool |
| Memory (model + runtime) | ~95 MB | |
| False positive rate (synthetic) | ~96% | **Not representative** — simplistic speech gen, no EchoGuard |

⚠️ **Real-world validation required:** Synthetic benchmarks use generated sine-wave speech without room acoustics, speaker/microphone coupling, or EchoGuard integration. Run `python tools/test_barge_in_performance.py` on target hardware with actual audio devices.

### Known Limitations

1. **Pipeline engine only** — Does not work with Gemini Live (server-side turn detection)
2. **EchoGuard calibration** — Requires assistant to speak first for reference fingerprint
3. **Threshold tuning** — Default 0.50 works for quiet rooms; noisy environments may need 0.60–0.70
4. **Minimum frames** — Default 3 (180 ms); increase for noise rejection, decrease for responsiveness
5. **No GPU acceleration** — Silero ONNX runs on CPU by design (MIT license, no CUDA dependency)
6. **Model download** — First use downloads ~5 MB from Hugging Face (`onnx-community/silero-vad`)

### Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| Interrupts on own voice | EchoGuard not calibrated | Wait for first TTS to complete; EchoGuard learns from playback |
| Too sensitive (false positives) | Threshold too low | Increase threshold to 0.60–0.70 in UI |
| Missed interruptions | Threshold too high / min_frames too high | Decrease threshold to 0.30–0.40; reduce min_frames to 1–2 |
| "onnxruntime not found" | Missing dependency | Click TEST in providers panel → auto-installs `onnxruntime` + `huggingface_hub` + `tqdm` |
| High CPU on idle | VAD running unnecessarily | Ensure `jarvis_speaking` guard in `_listen_audio` — VAD only runs during TTS |

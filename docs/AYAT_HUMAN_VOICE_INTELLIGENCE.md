# AYAT Human Voice & Emotional Intelligence System

**Date:** 2026-12-09 (Asia/Calcutta)  
**Branch:** `cursor/master-audit-architecture-705a`  
**Principle:** One shared pipeline façade over the existing PyQt Live + FastAPI/React transports. No competing primary voice OS (no parallel Pipecat + LiveKit Agents + TEN).

## Supported spoken-language contract

AYAT's user-facing spoken conversation modes are **Hinglish and Urdu only**. Hindi-only, Odia-only and English-only are not product-supported voice modes. Internal models may detect additional scripts or languages for diagnostics, but that does not make them supported assistant languages. The runtime router now rejects unsupported-language TTS explicitly, and the Windows SAPI fallback may use only a female voice whose installed culture exactly matches the supported Hinglish-target (`hi-IN`) or Urdu (`ur-IN`) locale; it must never select an arbitrary system voice. Hinglish must be tested as real code-mixed speech (Roman and mixed-script samples); Urdu must be tested in Urdu script and Roman Urdu. Do not claim a model supports either language until its licence, quality and runtime cost are verified on consented samples.

## Architecture (actual)

```
LIVE AUDIO INPUT
  Desktop: sounddevice + wake_word + EchoGuard + PTT  (main.py / Gemini Live or PipelineEngine)
  Web OS:  MediaRecorder + browser RMS VAD → /api/voice/transcribe

AUDIO PERCEPTION (façade: core/human_voice/)
  Reuses audio_intelligence, audio_devices, Whisper vad_filter
  Adapter registry marks Silero/DeepFilterNet/openWakeWord/pyannote as optional

SPEECH INTELLIGENCE
  ASR: voice_pipeline + providers/stt_whisper (faster-whisper)
  Language: human_voice.language_intel → voice_router.detect_language (Hinglish/Urdu target; heuristic confidence only)
  Emotion: human_voice.emotion_layers → emotion_engine (text cues; vocal models optional)

CONVERSATION BRAIN
  conversation_engine.chat_turn (wired through human_voice.pipeline.process_text_turn)

RESPONSE & VOICE CONTROL
  personality + prosody + route_voice + voice_pipeline.synthesize_speech

OBSERVABILITY
  event_bus + /api/voice/intelligence status
```

## Capability honesty matrix

| Capability | Status | Implementation |
|---|---|---|
| Mic capture (desktop / web) | Working | `main.py` / `ConversationPanel` |
| Wake word | Optional working | `core/wake_word.py` (openWakeWord; phrase still `hey_jarvis` until AYAT model) |
| VAD | Partial | Whisper `vad_filter`, energy VAD, browser RMS; Silero package not driven |
| Denoise / AEC DSP | Stub | Browser constraints + profile metadata; DeepFilterNet not installed as primary |
| ASR (multi-lang Whisper) | Working when installed | `faster-whisper` |
| Hinglish / Urdu LID | Partial heuristic | `language_intel` + `voice_router`; other script detection is diagnostic only |
| Additional-language detection | Internal diagnostic only | Not an AYAT spoken-language mode or a supported routing promise |
| Diarization / speaker ID | Not implemented | Adapter: `deferred` (pyannote / WeSpeaker / SpeechBrain) |
| Emotion (text cues) | Working | `emotion_engine` + layered façade |
| Vocal emotion models | Deferred | Emotion2Vec+ / SenseVoice **not** claimed for Hindi/Urdu/Odia |
| Environmental sound events | Deferred | OpenAudio / SenseVoice adapters registered only |
| Urdu/Hinglish target TTS | PARTIAL / provider-dependent | Explicit runtime language gate; VEXYL Urdu/Hinglish target → optional provider fallbacks; unsupported language requests are refused rather than sent to an unrelated voice |
| IndicF5 / Piper / Kokoro | Catalogued | IndicF5 in router catalog; Piper provider exists; not sole primary |
| Barge-in | Partial | Web stop-on-mic; desktop interrupt UI; mid-speech voice barge-in disabled |
| Personality profiles | Working (config) | `human_voice.personality` |
| Voice memory | Partial | Preferences via `memory_manager` + chat history |
| Pipecat / LiveKit / Bolo | Evaluated, not installed | Secondary/optional transports behind adapters only |

## Evaluated projects (do not install blindly)

| Project | Role | Decision |
|---|---|---|
| Bolo Speech | All-in-one Indian speech platform | **Evaluate** as optional backend adapter; validate Hinglish/Urdu quality and voice suitability before using as provider |
| Pipecat | Voice-agent orchestrator | **Preferred future** orchestrator adapter — not co-primary with Live |
| LiveKit | WebRTC transport | **Preferred future** transport — not a second mic owner |
| WhisperLiveKit | Streaming ASR | Future streaming adapter |
| SenseVoiceSmall | ASR/LID/emotion (CJK+EN) | English-optional only; **not** Indian-language emotion engine |
| OpenAudio / Emotion2Vec+ | Vocal emotion / events | Deferred (CPU/RAM); interface reserved |
| pyannote / SpeechBrain / WeSpeaker | Diarization / embeddings | Deferred; consent-based enrollment only |
| IndicF5 / VEXYL / Hinglish TTS / Piper | TTS | VEXYL primary when online; others fallback/catalog |
| Silero VAD | Speech start/stop | Adapter `vad_silero.py`; optional refine via `AYAT_SILERO_VAD=1` |
| DeepFilterNet | Denoise | Adapter `denoise.py` (passthrough if missing) |
| openWakeWord | Wake phrase | `core/wake_word.py` — UX “Hey Ayat”; `hey_jarvis` fallback until custom model |
| pyannote.audio | Diarization | Adapter `diarization.py` (needs HF token; not identity) |
| WhisperLiveKit | Streaming ASR | Adapter `streaming_asr.py` — registered, not co-primary mic owner |

## Ethics (non-negotiable)

- Emotion labels are **candidate cues**, never claimed inner truth.
- Diarization ≠ identity. Enrollment is opt-in and consent-based.
- SenseVoiceSmall must not be marketed as Hindi/Urdu/Odia ASR/emotion.
- Voice cloning only with owned/permissioned reference audio.
- Mic permission, visible recording state, and retention controls required for continuous perception features.

## Phase status

| Phase | Scope | Status |
|---|---|---|
| 0 | Inventory existing stack | Done (repo audit) |
| 1 | Unified façade, language/emotion layers, personality, Voice Studio API, honesty registry | **This delivery** |
| 2 | Drive Silero VAD optionally; sticky language; fix barge-in testing | Next |
| 3 | Optional Bolo/Pipecat/LiveKit adapters behind interfaces | Later |
| 4 | Diarization + consent speaker profiles | Later |
| 5 | Vocal emotion / sound-event models with CPU gates | Later |
| 6 | Full Voice Benchmark suite with consented fixtures | Later |

## Module map

| Module | Path |
|---|---|
| Façade | `core/human_voice/` |
| Legacy TTS/STT ladder | `core/voice_pipeline.py` (kept) |
| Voice routing | `core/voice_router.py` (kept) |
| Emotion engine | `core/emotion_engine.py` (kept, Qt-free paths) |
| Desktop duplex | `main.py` + `providers/engine_pipeline.py` |
| Web duplex | `ConversationPanel.tsx` + dashboard voice APIs |

# Voice and Spoken-Language Contract

## 1. Authoritative Spoken-Language Scope
AYAT's defined spoken-language scope is strictly:
1. **Hinglish** (code-switched Hindi/English in natural Indian conversation)
2. **Urdu** (Indian Urdu / Roman Urdu / Urdu script)

Hindi-only (Devanagari-only) and English-only utterances are flagged as `UNSUPPORTED_SPOKEN_LANGUAGE` (`supported_spoken_language: False`) in `core/voice_router.py` and rejected before TTS synthesis in `core/voice_pipeline.py`.

## 2. Voice Routing & Fallback Ladder
1. **VEXYL-TTS (`providers/tts_vexyl.py`):** Primary self-hosted Indic-Parler server (`Divya` for Hinglish, `Zainab` for Urdu). Preferred voice IDs cannot override detected language scope.
2. **Sarvam Bulbul V4 Flash (`providers/tts_sarvam.py`):** Hinglish cloud fallback (`simran_enhi_companion` / `ishita_enhi_companion`).
3. **Microsoft Azure Neural TTS (`providers/tts_azure.py`):** Urdu-specific fallback (`ur-IN-GulNeural`). Hinglish is never routed to Hindi-only `hi-IN-SwaraNeural`.
4. **Microsoft Edge Neural TTS (`providers/tts_edge.py`):** Optional `edge-tts` fallback when installed.
5. **OpenAI TTS (`providers/tts_openai.py`):** Optional `gpt-4o-mini-tts` / `tts-1-hd` fallback when `OPENAI_API_KEY` is configured.
6. **Windows SAPI Female Fallback (`_sapi_synthesize_wav`):** Requires an installed, enabled female voice matching the exact target locale (`hi-IN` for Hinglish, `ur-IN` for Urdu). Arbitrary `en-US` fallback is forbidden.

## 3. Speech Recognition & Diagnostics
- Browser `MediaRecorder` captures utterances (preserving `.webm` / `.ogg` / `.wav` container suffix) and posts to `/api/voice/transcribe` (`asyncio.to_thread`).
- Server-side `faster-whisper` (`small`, `int8`, `beam_size=5`, cached via `_WHISPER_LOCK`) transcribes with Hinglish/Urdu contextual prompt and confidence/no-speech checks.
- Pronunciation normalizer (`core/pronunciation.py` & `core/text_normalizer.py`) maps `Tarik`/`Tariq` to `TAA-rik Islam` for speech only.

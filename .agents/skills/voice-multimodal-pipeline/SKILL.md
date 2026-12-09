---
name: voice-multimodal-pipeline
description: >-
  Builds and debugs STT, TTS, voice identity, turn-taking, camera and screen pipelines with privacy controls. Don’t use for text-only apps.
---

# Voice and Multimodal Pipeline

## Separate the pipeline
Input device → VAD/wake-word (optional) → STT → transcript normalization/language detection → conversation state → model router/orchestrator → response text → TTS voice profile → output device.

Keep vision/camera/screen flows separate from speech unless the product explicitly needs realtime multimodal sessions.

## Diagnose voice mismatch
- Inspect the actual input capture device and STT model/locale.
- Inspect the configured TTS engine, speaker ID, language profile, fallback engine and output device.
- Verify assistant identity and speaker map are persisted and loaded consistently.
- Test each language/profile independently.
- Log selected engine/voice/profile IDs (not private audio content).
- Make fallback explicit and visible. Never silently switch to an unintended gender or speaker.
- Test interruption, barge-in, timeouts, silence, noisy input, device disconnect and provider unavailable.

## Identity rules
Input speaker identity and assistant output voice are independent. Do not infer gender/identity from pitch alone. Use a configured voice profile for assistant output. Keep voice switching intentional and deterministic.

## Privacy
Require explicit microphone/camera/screen permission, visible active status, stop control, retention settings and safe defaults. Never enable covert monitoring.

## Example project-specific profile
For an AYAT-like configuration, Divya may be tested for Hindi/Hinglish and Zainab for Urdu with a selected TTS runtime such as VEXYL-TTS. This is only an example; do not impose these profiles on another project. Verify current repository, licensing, model availability and actual runtime compatibility.

---
name: ayat-human-emotion-engine
description: AYAT Human Emotion Intelligence, Expression, Voice & Behaviour Engine — multi-emotion detection, Islamic expressions (sukoon, shukr, sabr, haya, rahmah), unified response plans, and ethical transparency.
---

# AYAT Human Emotion Engine

## Rules
1. Always generate a unified response plan (`core/emotion_engine.py: build_response_plan`) shared by voice style, facial expression, gesture, and timing.
2. Never claim camera or voice signals reveal a person's true inner emotional state; mark predictions uncertain and allow user correction (`apply_user_correction`).
3. Keep all 21+ emotions (including `sukoon`, `shukr`, `sabr`, `haya`, `rahmah`) extensible via `config/emotions.json`.
4. Synchronize `HoloAvatar` and `AyatCore3D` strictly with real speech/audio activity and never freeze facial expressions.
